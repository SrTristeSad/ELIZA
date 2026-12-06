"""Atomic, CPU-portable checkpoints. Resume only the identical dataset/config."""
import os
import hashlib
import math
from pathlib import Path

def cpu_tree(value):
    import torch
    if isinstance(value,torch.Tensor):return value.detach().cpu()
    if isinstance(value,dict):return {k:cpu_tree(v) for k,v in value.items()}
    if isinstance(value,list):return [cpu_tree(v) for v in value]
    if isinstance(value,tuple):return tuple(cpu_tree(v) for v in value)
    return value

def atomic_save(path,data):
    import torch
    temp=path.with_suffix('.tmp')
    try:
        torch.save(cpu_tree(data),temp)
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)

def config(args,kind,vocab,batch):
    import json
    from studio.shared.io import sha
    return {'kind':kind,'data_sha256':sha(args.input),'hidden':args.hidden,'batch':batch,
            'vocab_sha256':hashlib.sha256(json.dumps([vocab.words,vocab.merges],separators=(',',':')).encode()).hexdigest(),
            'prepared_sha256':sha(args.prepared) if getattr(args,'prepared',None) else None,
            'pretrained_sha256':sha(args.pretrained/'pretrained.json') if getattr(args,'pretrained',None) else None}

def start(args,model,opt,cfg):
    import torch
    if not getattr(args,'resume',False):
        args.output.mkdir(parents=True,exist_ok=False)
        return 0,float('inf'),0,0,[]
    path=args.output/'last.pt'
    if not path.is_file():raise ValueError('Checkpoint de retomada inexistente.')
    state=torch.load(path,map_location='cpu',weights_only=True)
    if state.get('config')!=cfg:raise ValueError('Checkpoint incompatível com corpus, vocabulário, lote ou arquitetura.')
    if state['epoch']>=args.epochs:raise ValueError('Informe um total de épocas maior que a época concluída.')
    if not (args.output/'checkpoint.pt').is_file():raise ValueError('Melhor checkpoint ausente.')
    model.load_state_dict(state['model']);opt.load_state_dict(state['optimizer'])
    torch.set_rng_state(state['rng'])
    print(f"Retomando da época {state['epoch']+1}",flush=True)
    return state['epoch'],state['best'],state['best_epoch'],state['stale'],state['curve']

def save_last(args,model,opt,cfg,epoch,best,best_epoch,stale,curve):
    import torch
    atomic_save(args.output/'last.pt',dict(config=cfg,model=model.state_dict(),optimizer=opt.state_dict(),
        epoch=epoch,best=best,best_epoch=best_epoch,stale=stale,curve=curve,rng=torch.get_rng_state()))
