"""ELIZA Studio: independent, CPU-only corpus preparation (Python standard library)."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata
from tokenizer import ByteBPE, normalize

SPLITS = ('train', 'validation', 'test')
MAX_ROWS = 20000
MAX_BYTES = 16 * 1024 * 1024
MAX_TOKENS = 160
ALIASES = dict(vc='voce', vcs='voces', c='com', q='que', pq='porque', tb='tambem',
               tbm='tambem', to='estou', tava='estava', ta='esta', n='nao', num='nao',
               pra='para', pro='para o', blz='beleza')
PII = re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b|(?:\+55\s*)?\(?\d{2}\)?[\s-]*9?\d{4}-?\d{4}\b')
MARKUP = re.compile(r'</?[A-Za-z][^<>]{0,200}>|https?://\S+', re.I)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_json(path, limit=MAX_BYTES):
    if path.stat().st_size > limit:
        raise ValueError('Arquivo acima do limite.')
    return json.loads(path.read_text(encoding='utf-8-sig'))

def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')

def key(text):
    s = ''.join(c for c in unicodedata.normalize('NFD', text.lower()) if not unicodedata.combining(c))
    return ' '.join(ALIASES.get(w,w) for w in re.findall(r'\w+', s))

def read_rows(path, source=None):
    if path.stat().st_size > MAX_BYTES:
        raise ValueError('Entrada acima de 16 MiB.')
    if path.suffix.lower() == '.jsonl':
        rows = []
        with path.open(encoding='utf-8-sig') as f:
            for line in f:
                if line.strip():
                    rows.append(json.loads(line))
                    if len(rows) > MAX_ROWS: raise ValueError('Limite de pares excedido.')
    elif path.suffix.lower() in ('.txt','.tsv'):
        if not source or not source.strip(): raise ValueError('TXT/TSV exige --source; um par pergunta TAB resposta por linha.')
        rows = []
        with path.open(encoding='utf-8-sig') as f:
            for i,line in enumerate(f,1):
                if not line.strip(): continue
                parts = line.rstrip('\r\n').split('\t')
                if len(parts) != 2: raise ValueError(f'Linha {i}: esperado pergunta TAB resposta.')
                ident=f'import-{i}'
                rows.append(dict(id=ident,group=ident,source=source,mode='normal',category='importado',
                                 prompt=parts[0],reply=parts[1],reviewed=False))
                if len(rows)>MAX_ROWS:raise ValueError('Limite de pares excedido.')
    else:
        rows = read_json(path)
        if isinstance(rows,dict) and set(rows)==set(SPLITS):
            if not all(isinstance(rows[k],list) for k in SPLITS):raise ValueError('Divisões inválidas.')
            rows=[r for k in SPLITS for r in rows[k]]
    if not isinstance(rows,list) or not 0<len(rows)<=MAX_ROWS:
        raise ValueError('Esperado 1 a 20.000 pares em JSON, JSONL ou TSV.')
    return rows

def text_field(value, maxlen):
    if not isinstance(value,str):raise ValueError('campo_invalido')
    # Keep punctuation, accents, slang, casing. Collapse whitespace; reject hidden controls.
    if any(unicodedata.category(c) in ('Cc','Cf','Cs') and c not in '\r\n\t' for c in value):
        raise ValueError('controle_invisivel')
    s=' '.join(unicodedata.normalize('NFC',value).split())
    if not s or len(s)>maxlen or not key(s):raise ValueError('vazio_ou_longo')
    if PII.search(s):raise ValueError('possivel_dado_pessoal')
    if MARKUP.search(s):raise ValueError('markup_ou_link')
    return s

def clean_row(r):
    if not isinstance(r,dict):raise ValueError('registro_invalido')
    if r.get('mode')!='normal' or r.get('category')=='conhecimento':
        raise ValueError('fora_do_escopo')
    if r.get('language','pt-BR')!='pt-BR':raise ValueError('idioma_nao_aprovado')
    out={}
    for name,limit in [('id',160),('source',160),('group',160),('category',40)]:
        v=r.get(name)
        if not isinstance(v,str) or not v.strip() or len(v)>limit or any(unicodedata.category(c) in ('Cc','Cf','Cs') for c in v):
            raise ValueError('metadados_invalidos')
        out[name]=v.strip()
    out.update(mode='normal',language='pt-BR',reviewed=r.get('reviewed') is True,
               prompt=text_field(r.get('prompt'),500),reply=text_field(r.get('reply'),1000))
    groups=r.get('related_groups',[])
    if not isinstance(groups,list) or len(groups)>MAX_ROWS:raise ValueError('grupos_invalidos')
    links={(out['source'],out['group'])}
    for pair in groups:
        if not isinstance(pair,list) or len(pair)!=2 or any(not isinstance(x,str) or not x.strip() or len(x)>160 or any(unicodedata.category(c) in ('Cc','Cf','Cs') for c in x) for x in pair):
            raise ValueError('grupos_invalidos')
        links.add(tuple(pair))
    out['related_groups']=[list(p) for p in sorted(links)]
    return out

def clean(rows):
    approved=[];pending=[];rejected=[];seen_ids=set();seen={}
    # Prefer reviewed records in a duplicate pair. Keep all source-group links.
    for i,r in sorted(enumerate(rows,1),key=lambda x:not(isinstance(x[1],dict) and x[1].get('reviewed') is True)):
        try:
            row=clean_row(r)
            if row['id'] in seen_ids:raise ValueError('id_duplicado')
            seen_ids.add(row['id'])
            k=(key(row['prompt']),key(row['reply']))
            if k in seen:
                prior=seen[k]
                prior['related_groups']=[list(p) for p in sorted({tuple(p) for p in prior['related_groups']+row['related_groups']})]
                raise ValueError('par_duplicado')
            seen[k]=row
            (approved if row['reviewed'] else pending).append(row)
        except ValueError as exc:
            rejected.append({'record':i,'reason':str(exc)})
    report={'input':len(rows),'approved':len(approved),'pending':len(pending),'rejected':len(rejected),
            'reasons':dict(Counter(r['reason'] for r in rejected)),
            'rejected_records':sorted(rejected,key=lambda r:r['record'])}
    return approved,pending,report

def split_rows(rows):
    if not isinstance(rows,list) or not 3<=len(rows)<=MAX_ROWS:raise ValueError('São necessários ao menos três pares aprovados.')
    approved,pending,report=clean(rows)
    if pending or report['rejected'] or len(approved)!=len(rows):
        raise ValueError('Entrada deve ser cleaned.json, sem pendências ou rejeições.')
    parents=list(range(len(approved)));owners={}
    def root(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]];i=parents[i]
        return i
    for i,r in enumerate(approved):
        # Group repeated prompts AND replies, and all linked source conversations.
        keys=[('p',key(r['prompt'])),('r',key(r['reply']))]+[('g',*p) for p in r['related_groups']]
        for k in keys:
            if k in owners:parents[root(i)]=root(owners[k])
            else:owners[k]=i
    groups=defaultdict(list)
    for i,r in enumerate(approved):groups[root(i)].append(r)
    if len(groups)<3:raise ValueError('Menos de três grupos independentes. Amplie o corpus.')
    result={k:[] for k in SPLITS}
    ordered=sorted(groups.values(),key=lambda g:(-len(g),min(r['id'] for r in g)))
    target=dict(zip(SPLITS,(len(rows)*.8,len(rows)*.1,len(rows)*.1)))
    for i,g in enumerate(ordered):
        empty=[k for k in SPLITS if not result[k]]
        available=empty if len(ordered)-i==len(empty) else SPLITS
        dest=max(available,key=lambda k:target[k]-len(result[k]))
        result[dest].extend(g)
    if not all(result.values()):raise ValueError('Divisão vazia.')
    return result

def check_split(data):
    if not isinstance(data,dict) or set(data)!=set(SPLITS) or not all(isinstance(data[k],list) and data[k] for k in SPLITS):
        raise ValueError('Divisão inválida ou vazia.')
    if sum(len(data[k]) for k in SPLITS)>MAX_ROWS:raise ValueError('Limite de pares excedido.')
    owners={};ids=set()
    for split in SPLITS:
        for r in data[split]:
            row=clean_row(r)
            if not row['reviewed'] or row!=r or row['id'] in ids:raise ValueError('Par não limpo, não aprovado ou duplicado.')
            ids.add(row['id'])
            keys=[('p',key(row['prompt'])),('r',key(row['reply']))]+[('g',*p) for p in row['related_groups']]
            for k in keys:
                if k in owners and owners[k]!=split:raise ValueError('Vazamento entre conjuntos.')
                owners[k]=split
    return data

def tokenize_split(data, split_hash, size=512, min_count=3):
    check_split(data)
    vocab=ByteBPE.fit((r[f] for r in data['train'] for f in ('prompt','reply')),size,min_count)
    encoded={};stats={}
    for split in SPLITS:
        encoded[split]=[]
        counts=[]
        for r in data[split]:
            p=vocab.encode(r['prompt']);a=vocab.encode(r['reply'])
            if not p or not a or max(len(p),len(a))>MAX_TOKENS:
                raise ValueError(f"Par {r['id']} excede {MAX_TOKENS} tokens por campo; divida ou revise o texto.")
            encoded[split].append({'id':r['id'],'prompt':p,'reply':a})
            counts.extend((len(p),len(a)))
        stats[split]={'pairs':len(encoded[split]),'tokens':sum(counts),'max_field_tokens':max(counts)}
    return {'format':'eliza-prepared-1','split_sha256':split_hash,'vocabulary':vocab.words,'merges':vocab.merges,
            'tokenizer':'byte-bpe','splits':encoded,'statistics':stats}

class PreparedBPE(ByteBPE):
    def __init__(self,words,merges,cache):
        super().__init__(words,merges);self.cache=cache
    def encode(self,text):
        k=normalize(text)
        return list(self.cache[k]) if k in self.cache else super().encode(text)

def load_prepared(path, split_path, data):
    check_split(data)
    bundle=read_json(path,64*1024*1024)
    if bundle.get('format')!='eliza-prepared-1' or bundle.get('split_sha256')!=sha(split_path):
        raise ValueError('Pacote incompatível com a divisão dos dados.')
    vocab=ByteBPE(bundle['vocabulary'],bundle['merges']);cache={}
    for k in SPLITS:
        rows=bundle['splits'][k]
        if len(rows)!=len(data[k]):raise ValueError('Quantidade de pares incompatível.')
        for row,encoded in zip(data[k],rows):
            if encoded['id']!=row['id']:raise ValueError('IDs fora de ordem.')
            for field in ('prompt','reply'):
                ids=encoded[field];text=normalize(row[field])
                if not isinstance(ids,list) or not 0<len(ids)<=MAX_TOKENS or any(type(i)!=int or not 5<=i<len(vocab.words) for i in ids):
                    raise ValueError('Tokens inválidos.')
                if vocab.decode(ids)!=text or (text in cache and cache[text]!=ids):raise ValueError('Tokens inconsistentes.')
                cache[text]=ids
    return PreparedBPE(vocab.words,vocab.merges,cache)

def main():
    p=argparse.ArgumentParser(description='ELIZA Studio: limpeza, divisão e tokenização sem PyTorch.')
    sub=p.add_subparsers(dest='command',required=True)
    c=sub.add_parser('clean');c.add_argument('input',type=Path);c.add_argument('output',type=Path);c.add_argument('--source')
    s=sub.add_parser('split');s.add_argument('input',type=Path);s.add_argument('output',type=Path)
    t=sub.add_parser('tokenize');t.add_argument('input',type=Path);t.add_argument('output',type=Path)
    t.add_argument('--vocab',type=int,default=512,choices=range(261,1025));t.add_argument('--min-count',type=int,default=3,choices=range(2,21))
    a=p.parse_args()
    try:
        if a.command=='clean':
            approved,pending,report=clean(read_rows(a.input,a.source))
            a.output.mkdir(parents=True,exist_ok=False)
            write_json(a.output/'cleaned.json',approved);write_json(a.output/'pending.json',pending)
            write_json(a.output/'clean-report.json',report)
            print(json.dumps({k:v for k,v in report.items() if k!='rejected_records'},ensure_ascii=False))
        elif a.command=='split':
            result=split_rows(read_json(a.input));write_json(a.output,result)
            print(json.dumps({k:len(v) for k,v in result.items()}))
        else:
            data=read_json(a.input);bundle=tokenize_split(data,sha(a.input),a.vocab,a.min_count)
            write_json(a.output,bundle);print(json.dumps({'vocabulary':len(bundle['vocabulary']),'splits':bundle['statistics']},ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(f'Falha: {exc}',file=sys.stderr);return 1
    return 0

if __name__=='__main__':sys.exit(main())
