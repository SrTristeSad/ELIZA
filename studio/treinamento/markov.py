"""Estimativa de frequências Markov exclusivamente a partir do treino."""
import collections
from studio.runtime.model import SEP, EOS, encode, key

def markov(rows, vocab):
    table = collections.defaultdict(collections.Counter)
    for row in rows:
        history = [SEP]
        for t in encode(row['reply'], vocab) + [EOS]:
            for n in range(min(3,len(history))+1):
                table[key(history[-n:] if n else [])][t] += 1
            history.append(t)
    return {k:dict(v) for k,v in table.items()}
