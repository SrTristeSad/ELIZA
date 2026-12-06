"""Normalização, revisão, deduplicação e filtragem."""
from collections import Counter
import re
import unicodedata
from studio.shared.io import MAX_ROWS

ALIASES = dict(vc='voce', vcs='voces', c='com', q='que', pq='porque', tb='tambem',
               tbm='tambem', to='estou', tava='estava', ta='esta', n='nao', num='nao',
               pra='para', pro='para o', blz='beleza')
PII = re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b|(?:\+55\s*)?\(?\d{2}\)?[\s-]*9?\d{4}-?\d{4}\b')
MARKUP = re.compile(r'</?[A-Za-z][^<>]{0,200}>|https?://\S+', re.I)

def key(text):
    s = ''.join(c for c in unicodedata.normalize('NFD', text.lower()) if not unicodedata.combining(c))
    return ' '.join(ALIASES.get(w,w) for w in re.findall(r'\w+', s))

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
