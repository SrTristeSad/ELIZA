"""Biblioteca de textos naturais e preparação causal, sem dependências externas."""
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from studio.tokenizacao.bpe import ByteBPE, normalize
from studio.limpeza.cleaner import PII
from studio.shared.io import SPLITS

MAX_DOCUMENT_BYTES=1024*1024
MAX_LIBRARY_BYTES=8*1024*1024
MAX_DOCUMENTS=1000
WINDOW=128
BOS, EOS=2,4

def fingerprint(text):
    return hashlib.sha256(normalize(text).encode('utf-8')).hexdigest()

def metadata(value, field, limit=160):
    if not isinstance(value,str) or not value.strip() or len(value)>limit or any(unicodedata.category(c) in ('Cc','Cf','Cs') for c in value):
        raise ValueError('Informe '+field+' válido.')
    return value.strip()

def clean_text(raw):
    if not isinstance(raw,str) or len(raw.encode('utf-8'))>MAX_DOCUMENT_BYTES:
        raise ValueError('Limite de 1 MiB por documento.')
    text=unicodedata.normalize('NFC',raw.replace('\r\n','\n').replace('\r','\n'))
    text=''.join(c for c in text if c in '\n\t' or unicodedata.category(c) not in ('Cc','Cf','Cs'))
    text='\n'.join(' '.join(line.split()) for line in text.split('\n'))
    text=re.sub(r'\n{3,}','\n\n',text).strip()
    if not text or not any(c.isalnum() for c in text):
        raise ValueError('Texto vazio ou inválido.')
    if PII.search(text):
        raise ValueError('Possível e-mail, CPF ou telefone no texto. Revise antes de importar.')
    return text

def paragraphs(text):
    return [p.strip() for p in re.split(r'\n\s*\n',text) if p.strip()]

def stats(text):
    return dict(characters=len(text),words=len(text.split()),paragraphs=len(paragraphs(text)),
                sentences=sum(len([s for s in re.split(r'(?<=[.!?])\s+',p) if s.strip()]) for p in paragraphs(text)))

def document(ident,title,category,source,text,reviewed=False):
    title=metadata(title,'título');category=metadata(category,'categoria',80);source=metadata(source,'origem da obra')
    text=clean_text(text)
    return dict(id=metadata(ident,'identificador'),title=title,category=category,source=source,text=text,
                reviewed=reviewed is True,sha256=fingerprint(text),statistics=stats(text))

def divide(docs):
    if len(docs)<3:raise ValueError('Adicione pelo menos três obras independentes para treino, validação e teste.')
    if any(not d['reviewed'] for d in docs):raise ValueError('Revise todos os documentos antes de preparar.')
    parent=list(range(len(docs)));seen={}
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,d in enumerate(docs):
        keys=[('source',normalize(d['source'])),('doc',d['sha256'])]
        keys.extend(('paragraph',fingerprint(p)) for p in paragraphs(d['text']) if len(normalize(p))>=30)
        for k in keys:
            if k in seen:parent[root(i)]=root(seen[k])
            else:seen[k]=i
    groups=defaultdict(list)
    for i,d in enumerate(docs):groups[root(i)].append(d)
    if len(groups)<3:raise ValueError('As obras ou parágrafos repetidos formam menos de três grupos independentes.')
    ordered=sorted(groups.values(),key=lambda g:(-sum(len(d['text']) for d in g),min(d['id'] for d in g)))
    out={k:[] for k in SPLITS};weights={k:0 for k in SPLITS}
    total=sum(len(d['text']) for d in docs);targets=dict(zip(SPLITS,(total*.8,total*.1,total*.1)))
    for i,g in enumerate(ordered):
        empty=[k for k in SPLITS if not out[k]]
        choices=empty if len(ordered)-i==len(empty) else SPLITS
        dest=max(choices,key=lambda k:targets[k]-weights[k])
        out[dest].extend(g);weights[dest]+=sum(len(d['text']) for d in g)
    return out

def prepare_documents(docs,size=512):
    if type(size)!=int or not 261<=size<=1024:raise ValueError('Vocabulário de 261 a 1024 tokens.')
    split=divide(docs)
    vocab=ByteBPE.fit((p for d in split['train'] for p in paragraphs(d['text'])),size)
    sequences={};summary={}
    for name,items in split.items():
        seq=[]
        for d in items:
            for p in paragraphs(d['text']):
                ids=[BOS]+vocab.encode(p)+[EOS]
                # Each adjacent-token transition belongs to exactly one window.
                for start in range(0,len(ids)-1,WINDOW):
                    seq.append({'document':d['id'],'ids':ids[start:start+WINDOW+1]})
        sequences[name]=seq
        summary[name]=dict(documents=len(items),sequences=len(seq),tokens=sum(len(r['ids'])-1 for r in seq))
    return {'format':'eliza-text-causal-1','vocabulary':vocab.words,'merges':vocab.merges,
            'window':WINDOW,'splits':sequences,'documents':{k:[{a:d[a] for a in ('id','title','source','category','sha256')} for d in v] for k,v in split.items()},
            'statistics':summary}

def validate_bundle(data):
    if data.get('format')!='eliza-text-causal-1' or data.get('window')!=WINDOW:
        raise ValueError('Pacote de texto incompatível.')
    vocab=ByteBPE(data['vocabulary'],data['merges'])
    if set(data['splits'])!=set(SPLITS) or set(data['documents'])!=set(SPLITS):raise ValueError('Divisão inválida.')
    seen=set();sources=set();hashes=set()
    for k in SPLITS:
        ids=set()
        current_sources=set();current_hashes=set()
        for d in data['documents'][k]:
            ident=d['id'];source=normalize(d['source']);digest=d['sha256']
            if ident in seen or source in sources or digest in hashes:raise ValueError('Documento ou obra em mais de um conjunto.')
            seen.add(ident);ids.add(ident);current_sources.add(source);current_hashes.add(digest)
        sources.update(current_sources);hashes.update(current_hashes)
        if not ids or not data['splits'][k]:raise ValueError('Conjunto vazio.')
        used=set()
        for r in data['splits'][k]:
            tokens=r['ids']
            if r['document'] not in ids or not isinstance(tokens,list) or not 2<=len(tokens)<=WINDOW+1:
                raise ValueError('Sequência inválida.')
            if any(type(t)!=int or not 0<=t<len(vocab.words) or t in (0,1,3) for t in tokens) or BOS in tokens[1:] or EOS in tokens[:-1]:
                raise ValueError('Token causal inválido.')
            used.add(r['document'])
        if used!=ids:raise ValueError('Documento sem tokens.')
    return vocab
