"""Deterministic byte BPE. Learn merges on training text only."""
import collections
import re
import unicodedata
from functools import lru_cache

SPECIAL = ['<pad>', '<unk>', '<bos>', '<sep>', '<eos>']
BASE = SPECIAL + [f'{i:02x}' for i in range(256)]

def normalize(text):
    return ' '.join(unicodedata.normalize('NFC', text).lower().split())

def chunks(text):
    return [list(part.encode('utf-8')) for part in re.findall(r' ?\w+| ?[^\w\s]| +', normalize(text))]

def merge(seq, a, b, new):
    result=[]; i=0
    while i<len(seq):
        if i+1<len(seq) and seq[i]==a and seq[i+1]==b:
            result.append(new);i+=2
        else:
            result.append(seq[i]);i+=1
    return result

class ByteBPE:
    def __init__(self, words, merges):
        if not isinstance(words,list) or words[:261]!=BASE or len(words)!=len(set(words)) or len(words)>1024:
            raise ValueError('Invalid BPE vocabulary')
        if not isinstance(merges,list) or len(merges)!=len(words)-261:
            raise ValueError('Invalid BPE merges')
        self.words=words;self.merges=merges
        seen=set()
        for i,pair in enumerate(merges,261):
            if not isinstance(pair,list) or len(pair)!=2 or any(type(x)!=int or not 5<=x<i for x in pair):
                raise ValueError('Invalid BPE merge index')
            a,b=pair
            if (a,b) in seen or words[i]!=words[a]+words[b]:
                raise ValueError('Invalid BPE merge bytes')
            seen.add((a,b))
        self.pieces=[b'']*5+[bytes.fromhex(w) for w in words[5:]]
        self._encode_chunk=lru_cache(maxsize=8192)(self._encode_chunk_uncached)

    @classmethod
    def fit(cls, texts, size=512, min_count=3):
        if not 261<=size<=1024 or min_count<2: raise ValueError('Invalid BPE configuration')
        counts=collections.Counter(tuple(b+5 for b in part) for text in texts for part in chunks(text))
        words=BASE.copy();merges=[]
        while len(words)<size:
            pairs=collections.Counter()
            for seq,count in counts.items():
                for pair in zip(seq,seq[1:]):pairs[pair]+=count
            candidates=[(pair,count) for pair,count in pairs.items() if count>=min_count and words[pair[0]]+words[pair[1]] not in words]
            if not candidates:break
            (a,b),_=min(candidates,key=lambda x:(-x[1],x[0]))
            new=len(words);words.append(words[a]+words[b]);merges.append([a,b])
            updated=collections.Counter()
            for seq,count in counts.items():updated[tuple(merge(seq,a,b,new))]+=count
            counts=updated
        return cls(words,merges)

    def _encode_chunk_uncached(self,part):
        seq=[b+5 for b in part]
        for i,(a,b) in enumerate(self.merges,261):
            seq=merge(seq,a,b,i)
        return tuple(seq)

    def encode(self,text):
        out=[]
        for part in chunks(text):
            # Avoid caching enormous unique chunks.
            fn=self._encode_chunk if len(part)<=128 else self._encode_chunk_uncached
            out.extend(fn(tuple(part)))
        return out

    def decode(self,ids):
        return b''.join(self.pieces[i] for i in ids).decode('utf-8',errors='strict')
