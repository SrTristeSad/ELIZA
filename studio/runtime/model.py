"""Inferência GRU + Markov; NumPy, sem PyTorch."""
import hashlib, json, re, unicodedata
import numpy as np
from studio.tokenizacao.bpe import ByteBPE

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
