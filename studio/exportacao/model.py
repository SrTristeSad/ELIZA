"""Exporta pesos NumPy e manifesto sem alterar o formato de inferência."""
import json
import numpy as np
from studio.runtime.model import Runtime, digest
from studio.treinamento.markov import markov

def export_model(folder, model, vocab, words, hidden, tr):
    weights=folder/'weights.npz';np.savez_compressed(weights,**{k:t.detach().numpy() for k,t in model.state_dict().items()})
    meta={'format':3,'conditioning':'mean-prompt-embedding-concat','contrastive_margin':.20,'contrastive_weight':.35,'vocabulary':words,'merges':vocab.merges,'tokenizer':'byte-bpe','embedding':128,'hidden':hidden,'parameters':sum(p.numel() for p in model.parameters()),'weights_sha256':digest(weights),'markov':markov(tr,vocab),'mode':'normal','experimental':True}
    (args.output/'model.json').write_text(json.dumps(meta,ensure_ascii=False),encoding='utf-8');runtime=Runtime(args.output)
    return weights, meta, runtime
