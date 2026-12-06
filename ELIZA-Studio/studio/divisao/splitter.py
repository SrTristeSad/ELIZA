"""Divisão por grupos e verificação de vazamento."""
from collections import defaultdict
from studio.shared.io import SPLITS, MAX_ROWS
from studio.limpeza.cleaner import clean, clean_row, key

def split_rows(rows,allow_train_only=False):
    if not isinstance(rows,list) or not (1 if allow_train_only else 3)<=len(rows)<=MAX_ROWS:raise ValueError('São necessários ao menos três pares aprovados.')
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
    if len(groups)<3:
        if allow_train_only:return {'train':approved,'validation':[],'test':[]}
        raise ValueError('Menos de três grupos independentes. Amplie o corpus.')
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

def check_split(data,allow_train_only=False):
    if not isinstance(data,dict) or set(data)!=set(SPLITS) or not all(isinstance(data[k],list) for k in SPLITS) or not data['train'] or (not all(data.values()) and not (allow_train_only and not data['validation'] and not data['test'])):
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
