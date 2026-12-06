"""Aprende o vocabulário e salva/carrega tokens preparados."""
from studio.shared.io import SPLITS, MAX_TOKENS, read_json, sha
from studio.divisao.splitter import check_split
from studio.tokenizacao.bpe import ByteBPE, normalize

def tokenize_split(data, split_hash, size=512, min_count=3,allow_train_only=False):
    check_split(data,allow_train_only)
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
        stats[split]={'pairs':len(encoded[split]),'tokens':sum(counts),'max_field_tokens':max(counts,default=0)}
    return {'format':'eliza-prepared-1','split_sha256':split_hash,'vocabulary':vocab.words,'merges':vocab.merges,
            'tokenizer':'byte-bpe','evaluation':'independent' if data['test'] else 'train-only','splits':encoded,'statistics':stats}

class PreparedBPE(ByteBPE):
    def __init__(self,words,merges,cache):
        super().__init__(words,merges);self.cache=cache
    def encode(self,text):
        k=normalize(text)
        return list(self.cache[k]) if k in self.cache else super().encode(text)

def load_prepared(path, split_path, data,allow_train_only=False):
    check_split(data,allow_train_only)
    bundle=read_json(path,64*1024*1024)
    if bundle.get('format')!='eliza-prepared-1' or bundle.get('split_sha256')!=sha(split_path):
        raise ValueError('Pacote incompatível com a divisão dos dados.')
    if bundle.get('evaluation','independent')!=('independent' if data['test'] else 'train-only'):raise ValueError('Avaliação incompatível.')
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
