import argparse, collections, hashlib, json, math, re, unicodedata
from pathlib import Path
import numpy as np
from tokenizer import ByteBPE, normalize as normalize_bpe

SPECIAL = ['<pad>', '<unk>', '<bos>', '<sep>', '<eos>']
PAD, UNK, BOS, SEP, EOS = range(5)

def tokens(text):
    return re.findall(r'[^\W_]+|[.,!?;:]', unicodedata.normalize('NFC', text).lower(), re.UNICODE)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def encode(text, vocab):
    if isinstance(vocab,ByteBPE): return vocab.encode(text)[:160]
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
        if self.meta['format'] not in (1,2,3) or self.words[:5]!=SPECIAL or len(self.vocab)!=len(self.words) or not 5<len(self.words)<=1024:
            raise ValueError('Invalid vocabulary or format')
        if self.meta['format'] in (2,3): self.vocab=ByteBPE(self.words,self.meta['merges'])
        self.conditioned=self.meta['format']==3
        p=folder/'weights.npz'
        if p.stat().st_size>16_000_000 or digest(p)!=self.meta['weights_sha256']: raise ValueError('Invalid weights hash or size')
        e,h=self.meta['embedding'],self.meta['hidden']; v=len(self.words)
        if not 1<=e<=128 or not 1<=h<=448: raise ValueError('Invalid dimensions')
        shapes={'emb.weight':(v,e),'gru.weight_ih_l0':(3*h,e*(2 if self.conditioned else 1)),'gru.weight_hh_l0':(3*h,h),'gru.bias_ih_l0':(3*h,),'gru.bias_hh_l0':(3*h,),'out.weight':(v,h),'out.bias':(v,)}
        with np.load(p,allow_pickle=False) as z:
            self.w={k:z[k] for k in shapes}
        for k,shape in shapes.items():
            if self.w[k].shape!=shape or self.w[k].dtype!=np.float32 or not np.isfinite(self.w[k]).all(): raise ValueError('Invalid tensor '+k)
        self.h=h; self.table=self.meta['markov']
    def step(self,t,h,context=None):
        w=self.w; x=w['emb.weight'][t]
        if self.conditioned:
            if context is None: raise ValueError('Prompt context required')
            x=np.concatenate((x,context))
        a=w['gru.weight_ih_l0']@x+w['gru.bias_ih_l0']; b=w['gru.weight_hh_l0']@h+w['gru.bias_hh_l0']
        ar,az,an=np.split(a,3); br,bz,bn=np.split(b,3); r=sigmoid(ar+br); z=sigmoid(az+bz)
        h=(1-z)*np.tanh(an+r*bn)+z*h
        return h,w['out.weight']@h+w['out.bias']
    def start(self,prompt):
        h=np.zeros(self.h,np.float32); ids=encode(prompt,self.vocab)
        context=(self.w['emb.weight'][ids].mean(axis=0) if ids else np.zeros(self.meta['embedding'],np.float32)) if self.conditioned else None
        for t in [BOS]+ids+[SEP]: h,logits=self.step(t,h,context)
        return h,logits,context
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
        h,logits,context=self.start(prompt); history=[SEP]; rng=np.random.default_rng(seed); out=[]
        for _ in range(120 if isinstance(self.vocab,ByteBPE) else 40):
            p=self.probabilities(logits,history,alpha); p[[PAD,UNK,BOS,SEP]]=0
            if len(out)<3: p[EOS]=0
            best=np.argsort(p)[-8:]; p2=p[best]; p2/=p2.sum(); t=int(rng.choice(best,p=p2))
            if t==EOS: break
            out.append(t); history.append(t); h,logits=self.step(t,h,context)
        if isinstance(self.vocab,ByteBPE):
            try:return self.vocab.decode(out).strip().capitalize()
            except UnicodeDecodeError:return ''  # Never emit broken UTF-8.
        return re.sub(r'\s+([.,!?;:])',r'\1',' '.join(self.words[t] for t in out)).capitalize()

def train(args):
    import torch
    from torch import nn
    torch.set_num_threads(2); torch.manual_seed(42)
    data=json.loads(args.input.read_text(encoding='utf-8'))
    tr,va,te=(data[k] for k in ('train','validation','test'))
    if not all((tr,va,te)): raise ValueError('All splits must be nonempty')
    for row in tr+va+te:
        if row.get('mode')!='normal' or row.get('reviewed') is not True or row.get('category')=='conhecimento': raise ValueError('Only reviewed everyday dialogue')
    if args.prepared:
        from pipeline import load_prepared
        vocab=load_prepared(args.prepared,args.input,data)
    else:
        vocab=ByteBPE.fit([r[field] for r in tr for field in ('prompt','reply')],size=512,min_count=3)
    words=vocab.words
    for r in tr+va+te:
        if any(len(vocab.encode(r[field]))>160 for field in ('prompt','reply')):raise ValueError('Dialogue exceeds 160 subwords; split before training')
    class Net(nn.Module):
        def __init__(self):
            super().__init__();self.emb=nn.Embedding(len(words),128,padding_idx=PAD);self.gru=nn.GRU(256,args.hidden,batch_first=True);self.out=nn.Linear(args.hidden,len(words));self.drop=nn.Dropout(.15)
        def forward(self,x):
            emb=self.emb(x)
            mask=((x==SEP).cumsum(dim=1)==0)&(x!=BOS)&(x!=PAD)
            context=(emb*mask.unsqueeze(-1)).sum(dim=1)/mask.sum(dim=1,keepdim=True).clamp(min=1)
            features=torch.cat((emb,context.unsqueeze(1).expand_as(emb)),dim=-1)
            return self.out(self.drop(self.gru(self.drop(features))[0]))
    model=Net(); opt=torch.optim.AdamW(model.parameters(),lr=.002)
    def batch(rows,prompts=None):
        seq=[]; targets=[]
        for i,row in enumerate(rows):
            prompt=row['prompt'] if prompts is None else prompts[i]
            prefix=[BOS]+encode(prompt,vocab)+[SEP]; response=encode(row['reply'],vocab)+[EOS]; full=prefix+response
            seq.append(torch.tensor(full[:-1]));targets.append(torch.tensor([-100]*(len(prefix)-1)+response))
        return nn.utils.rnn.pad_sequence(seq,batch_first=True,padding_value=PAD),nn.utils.rnn.pad_sequence(targets,batch_first=True,padding_value=-100)
    lossfn=nn.CrossEntropyLoss(ignore_index=-100,reduction='none')
    def sequence_loss(x,y):
        values=lossfn(model(x).transpose(1,2),y).sum(dim=1)
        counts=(y!=-100).sum(dim=1)
        return values,counts
    def loss(rows,training):
        total=0.;n=0;model.train(training)
        order=torch.randperm(len(rows)).tolist() if training else list(range(len(rows)))
        for i in range(0,len(order),8):
            items=[rows[j] for j in order[i:i+8]];x,y=batch(items)
            with torch.set_grad_enabled(training):
                values,counts=sequence_loss(x,y); value=values.sum();count=int(counts.sum());objective=value/count
                if training:
                    # Contrast mismatched prompts from different categories; do not train on held-out text.
                    negatives=[]; valid=[]
                    for j,row in enumerate(items):
                        other=next((items[(j+k)%len(items)] for k in range(1,len(items)) if items[(j+k)%len(items)]['category']!=row['category'] and items[(j+k)%len(items)]['prompt']!=row['prompt'] and items[(j+k)%len(items)]['reply']!=row['reply']),None)
                        negatives.append(other['prompt'] if other else row['prompt']);valid.append(other is not None)
                    if any(valid):
                        nx,ny=batch(items,negatives);wrong,ncounts=sequence_loss(nx,ny);m=torch.tensor(valid,dtype=torch.bool)
                        contrast=torch.relu(.20+values/counts-wrong/ncounts)[m].mean()
                        objective=objective+.35*contrast
                    opt.zero_grad();objective.backward();nn.utils.clip_grad_norm_(model.parameters(),1.);opt.step()
            total+=value.item();n+=count
        return total/n
    args.output.mkdir(parents=True,exist_ok=False); best=float('inf'); best_epoch=0; stale=0; curve=[]
    for epoch in range(1,args.epochs+1):
        a=loss(tr,True);b=loss(va,False);print(f'epoch {epoch}: train={a:.4f} validation={b:.4f}',flush=True)
        curve.append({'epoch':epoch,'train_nll':a,'validation_nll':b})
        if b<best:
            best=b;best_epoch=epoch;stale=0
            torch.save({'model':model.state_dict(),'optimizer':opt.state_dict(),'epoch':epoch},args.output/'checkpoint.pt')
        else:stale+=1
        if stale>=4:
            print('Early stopping after 4 non-improving epochs.',flush=True);break
    model.load_state_dict(torch.load(args.output/'checkpoint.pt',weights_only=True)['model']);model.eval()
    weights=args.output/'weights.npz';np.savez_compressed(weights,**{k:t.detach().numpy() for k,t in model.state_dict().items()})
    meta={'format':3,'conditioning':'mean-prompt-embedding-concat','contrastive_margin':.20,'contrastive_weight':.35,'vocabulary':words,'merges':vocab.merges,'tokenizer':'byte-bpe','embedding':128,'hidden':args.hidden,'parameters':sum(p.numel() for p in model.parameters()),'weights_sha256':digest(weights),'markov':markov(tr,vocab),'mode':'normal','experimental':True}
    (args.output/'model.json').write_text(json.dumps(meta,ensure_ascii=False),encoding='utf-8');runtime=Runtime(args.output)
    with torch.no_grad():
        prompt=te[0]['prompt'];h,logits,context=runtime.start(prompt);prefix=[BOS]+encode(prompt,vocab)+[SEP];response=encode(te[0]['reply'],vocab)[:8]
        reference=model(torch.tensor([prefix+response]))[0].numpy()
        np.testing.assert_allclose(logits,reference[len(prefix)-1],rtol=1e-4,atol=2e-5)
        for j,t in enumerate(response):
            h,logits=runtime.step(t,h,context);np.testing.assert_allclose(logits,reference[len(prefix)+j],rtol=1e-4,atol=2e-5)
    def eval_mix(alpha,rows,shuffle=False):
        total=0.;n=0;unknown=0;byte_count=0
        for i,row in enumerate(rows):
            prompt=rows[(i+1)%len(rows)]['prompt'] if shuffle else row['prompt']
            h,logits,context=runtime.start(prompt);history=[SEP];byte_count+=len(normalize_bpe(row['reply']).encode('utf-8'))
            for t in encode(row['reply'],vocab)+[EOS]:
                total-=math.log(max(runtime.probabilities(logits,history,alpha)[t],1e-30));n+=1;unknown+=t==UNK;history.append(t);h,logits=runtime.step(t,h,context)
        return {'nll':total/n,'tokens':n,'unknown_tokens':unknown,'bits_per_byte_including_eos':total/(max(1,byte_count)*math.log(2))}
    alphas=(0.,.15,.35,.65,1.)
    validation={str(a):eval_mix(a,va) for a in alphas}; selected=min(alphas,key=lambda a:validation[str(a)]['nll'])
    report={'architecture':'prompt-conditioned-gru-v3','parameters':meta['parameters'],'tokenizer':'byte-bpe','vocabulary_size':len(words),'splits':{k:len(data[k]) for k in data},'data_sha256':digest(args.input),'best_epoch':best_epoch,'epochs_run':len(curve),'curve':curve,'validation_nll':best,'validation_mix':validation,'selected_alpha':selected,'test':{str(a):eval_mix(a,te) for a in (0.,.35,1.)},'selected_test':eval_mix(selected,te),'shuffled_prompt_test':eval_mix(selected,te,True),'weights_bytes':weights.stat().st_size,'numpy_torch_parity':True,'samples':[{'prompt':r['prompt'],'generated':runtime.generate(r['prompt'],selected,42+i)} for i,r in enumerate(te[:5])]}
    report['prompt_sensitivity_nll_delta']=report['shuffled_prompt_test']['nll']-report['selected_test']['nll']
    report['reference_v2']={'data_sha256':'1ea1a6c400f05738f1148078f922703cf0aabca7710e145781a6eb4881daef34','selected_test_nll':4.0466439214713805,'prompt_sensitivity_nll_delta':0.0031499507951156}
    report['same_data_as_v2']=report['data_sha256']==report['reference_v2']['data_sha256']
    report['prepared_sha256']=digest(args.prepared) if args.prepared else None
    (args.output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True);t=s.add_parser('train');t.add_argument('input',type=Path);t.add_argument('output',type=Path);t.add_argument('--epochs',type=int,default=20,choices=range(1,61));t.add_argument('--hidden',type=int,default=448,choices=[64,128,256,448]);t.add_argument('--prepared',type=Path,help='Use previously prepared tokenizer and cached token IDs');g=s.add_parser('generate');g.add_argument('model',type=Path);g.add_argument('prompt');g.add_argument('--alpha',type=float,default=.35);g.add_argument('--seed',type=int,default=42);a=p.parse_args()
    if a.command=='train':train(a)
    else:print(Runtime(a.model).generate(a.prompt,a.alpha,a.seed))
if __name__=='__main__':main()
