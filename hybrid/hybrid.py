import argparse, collections, hashlib, json, math, re, unicodedata
from pathlib import Path
import numpy as np

SPECIAL = ['<pad>', '<unk>', '<bos>', '<sep>', '<eos>']
PAD, UNK, BOS, SEP, EOS = range(5)

def tokens(text):
    return re.findall(r'[^\W_]+|[.,!?;:]', unicodedata.normalize('NFC', text).lower(), re.UNICODE)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def encode(text, vocab):
    return [vocab.get(t, UNK) for t in tokens(text)][:80]

def key(ids):
    return ','.join(map(str, ids))

def markov(rows, vocab):
    table = collections.defaultdict(collections.Counter)
    for row in rows:
        history = [SEP]
        for t in encode(row['reply'], vocab) + [EOS]:
            for n in range(min(3,len(history))+1):
                table[key(history[-n:] if n else [])][t] += 1
            history.append(t)
    return {k:dict(v) for k,v in table.items()}

def softmax(x):
    x = np.exp(x - np.max(x)); return x / x.sum()

def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-60,60)))

class Runtime:
    def __init__(self, folder):
        self.meta=json.loads((folder/'model.json').read_text(encoding='utf-8'))
        self.words=self.meta['vocabulary']; self.vocab={w:i for i,w in enumerate(self.words)}
        if self.meta['format']!=1 or self.words[:5]!=SPECIAL or len(self.vocab)!=len(self.words) or not 5<len(self.words)<=1024:
            raise ValueError('Invalid vocabulary or format')
        p=folder/'weights.npz'
        if p.stat().st_size>16_000_000 or digest(p)!=self.meta['weights_sha256']: raise ValueError('Invalid weights hash or size')
        e,h=self.meta['embedding'],self.meta['hidden']; v=len(self.words)
        if not 1<=e<=128 or not 1<=h<=448: raise ValueError('Invalid dimensions')
        shapes={'emb.weight':(v,e),'gru.weight_ih_l0':(3*h,e),'gru.weight_hh_l0':(3*h,h),'gru.bias_ih_l0':(3*h,),'gru.bias_hh_l0':(3*h,),'out.weight':(v,h),'out.bias':(v,)}
        with np.load(p,allow_pickle=False) as z:
            self.w={k:z[k] for k in shapes}
        for k,shape in shapes.items():
            if self.w[k].shape!=shape or self.w[k].dtype!=np.float32 or not np.isfinite(self.w[k]).all(): raise ValueError('Invalid tensor '+k)
        self.h=h; self.table=self.meta['markov']
    def step(self,t,h):
        w=self.w; a=w['gru.weight_ih_l0']@w['emb.weight'][t]+w['gru.bias_ih_l0']; b=w['gru.weight_hh_l0']@h+w['gru.bias_hh_l0']
        ar,az,an=np.split(a,3); br,bz,bn=np.split(b,3); r=sigmoid(ar+br); z=sigmoid(az+bz)
        h=(1-z)*np.tanh(an+r*bn)+z*h
        return h,w['out.weight']@h+w['out.bias']
    def start(self,prompt):
        h=np.zeros(self.h,np.float32)
        for t in [BOS]+encode(prompt,self.vocab)+[SEP]: h,logits=self.step(t,h)
        return h,logits
    def probabilities(self,logits,history,alpha):
        neural=softmax(logits); count=np.full(len(self.words),.01,dtype=np.float64)
        for n in range(min(3,len(history)),-1,-1):
            row=self.table.get(key(history[-n:] if n else []))
            if row:
                for t,c in row.items(): count[int(t)]+=c
                break
        count/=count.sum()
        return (1-alpha)*neural+alpha*count
    def generate(self,prompt,alpha=.35,seed=42):
        if not 0<=alpha<=1: raise ValueError('alpha must be 0..1')
        h,logits=self.start(prompt); history=[SEP]; rng=np.random.default_rng(seed); out=[]
        for _ in range(40):
            p=self.probabilities(logits,history,alpha); p[[PAD,UNK,BOS,SEP]]=0
            if len(out)<3: p[EOS]=0
            best=np.argsort(p)[-8:]; p2=p[best]; p2/=p2.sum(); t=int(rng.choice(best,p=p2))
            if t==EOS: break
            out.append(self.words[t]); history.append(t); h,logits=self.step(t,h)
        return re.sub(r'\s+([.,!?;:])',r'\1',' '.join(out)).capitalize()

def train(args):
    import torch
    from torch import nn
    torch.set_num_threads(2); torch.manual_seed(42)
    data=json.loads(args.input.read_text(encoding='utf-8'))
    tr,va,te=(data[k] for k in ('train','validation','test'))
    if not all((tr,va,te)): raise ValueError('All splits must be nonempty')
    for row in tr+va+te:
        if row.get('mode')!='normal' or row.get('reviewed') is not True or row.get('category')=='conhecimento': raise ValueError('Only reviewed everyday dialogue')
    freq=collections.Counter(t for r in tr for field in ('prompt','reply') for t in tokens(r[field]))
    words=SPECIAL+[w for w,_ in freq.most_common(1019)]; vocab={w:i for i,w in enumerate(words)}
    class Net(nn.Module):
        def __init__(self):
            super().__init__();self.emb=nn.Embedding(len(words),128,padding_idx=PAD);self.gru=nn.GRU(128,args.hidden,batch_first=True);self.out=nn.Linear(args.hidden,len(words))
        def forward(self,x):return self.out(self.gru(self.emb(x))[0])
    model=Net(); opt=torch.optim.AdamW(model.parameters(),lr=.002)
    def batch(rows):
        seq=[]; targets=[]
        for row in rows:
            prefix=[BOS]+encode(row['prompt'],vocab)+[SEP]; response=encode(row['reply'],vocab)+[EOS]; full=prefix+response
            seq.append(torch.tensor(full[:-1]));targets.append(torch.tensor([-100]*(len(prefix)-1)+response))
        return nn.utils.rnn.pad_sequence(seq,batch_first=True,padding_value=PAD),nn.utils.rnn.pad_sequence(targets,batch_first=True,padding_value=-100)
    lossfn=nn.CrossEntropyLoss(ignore_index=-100,reduction='sum')
    def loss(rows,training):
        total=0.;n=0;model.train(training)
        order=torch.randperm(len(rows)).tolist() if training else list(range(len(rows)))
        for i in range(0,len(order),8):
            x,y=batch([rows[j] for j in order[i:i+8]]); count=int((y!=-100).sum())
            with torch.set_grad_enabled(training):
                value=lossfn(model(x).reshape(-1,len(words)),y.reshape(-1))
                if training: opt.zero_grad();(value/count).backward();nn.utils.clip_grad_norm_(model.parameters(),1.);opt.step()
            total+=value.item();n+=count
        return total/n
    args.output.mkdir(parents=True,exist_ok=False); best=float('inf'); best_epoch=0
    for epoch in range(1,args.epochs+1):
        a=loss(tr,True);b=loss(va,False);print(f'epoch {epoch}: train={a:.4f} validation={b:.4f}',flush=True)
        if b<best:
            best=b;best_epoch=epoch
            torch.save({'model':model.state_dict(),'optimizer':opt.state_dict(),'epoch':epoch},args.output/'checkpoint.pt')
    model.load_state_dict(torch.load(args.output/'checkpoint.pt',weights_only=True)['model']);model.eval()
    weights=args.output/'weights.npz';np.savez_compressed(weights,**{k:t.detach().numpy() for k,t in model.state_dict().items()})
    meta={'format':1,'vocabulary':words,'embedding':128,'hidden':args.hidden,'parameters':sum(p.numel() for p in model.parameters()),'weights_sha256':digest(weights),'markov':markov(tr,vocab),'mode':'normal','experimental':True}
    (args.output/'model.json').write_text(json.dumps(meta,ensure_ascii=False),encoding='utf-8');runtime=Runtime(args.output)
    with torch.no_grad():
        prompt=te[0]['prompt'];_,logits=runtime.start(prompt);reference=model(torch.tensor([[BOS]+encode(prompt,vocab)+[SEP]]))[0,-1].numpy();np.testing.assert_allclose(logits,reference,rtol=1e-4,atol=2e-5)
    def eval_mix(alpha):
        total=0.;n=0;unknown=0
        for row in te:
            h,logits=runtime.start(row['prompt']);history=[SEP]
            for t in encode(row['reply'],vocab)+[EOS]:
                total-=math.log(max(runtime.probabilities(logits,history,alpha)[t],1e-30));n+=1;unknown+=t==UNK;history.append(t);h,logits=runtime.step(t,h)
        return {'nll':total/n,'tokens':n,'unknown_tokens':unknown}
    report={'parameters':meta['parameters'],'splits':{k:len(data[k]) for k in data},'best_epoch':best_epoch,'validation_nll':best,'test':{str(a):eval_mix(a) for a in (0.,.35,1.)},'weights_bytes':weights.stat().st_size,'numpy_torch_parity':True,'samples':[{'prompt':r['prompt'],'generated':runtime.generate(r['prompt'])} for r in te[:3]]}
    (args.output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True);t=s.add_parser('train');t.add_argument('input',type=Path);t.add_argument('output',type=Path);t.add_argument('--epochs',type=int,default=20,choices=range(1,61));t.add_argument('--hidden',type=int,default=448,choices=[64,128,256,448]);g=s.add_parser('generate');g.add_argument('model',type=Path);g.add_argument('prompt');g.add_argument('--alpha',type=float,default=.35);g.add_argument('--seed',type=int,default=42);a=p.parse_args()
    if a.command=='train':train(a)
    else:print(Runtime(a.model).generate(a.prompt,a.alpha,a.seed))
if __name__=='__main__':main()
