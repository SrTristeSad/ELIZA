"""Causal next-token training, compatible with dialogue GRU parameter shapes."""
import json
import math
from pathlib import Path
from studio.textos.corpus import validate_bundle
from studio.shared.io import sha, read_json

def pretrain(args):
    import torch
    from torch import nn
    import numpy as np
    torch.set_num_threads(2);torch.manual_seed(42)
    data=read_json(args.input,96*1024*1024)
    vocab=validate_bundle(data)
    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.emb=nn.Embedding(len(vocab.words),128,padding_idx=0)
            self.gru=nn.GRU(256,args.hidden,batch_first=True)
            self.out=nn.Linear(args.hidden,len(vocab.words))
            self.drop=nn.Dropout(.15)
        def forward(self,x):
            emb=self.emb(x)
            # No future information in conditioning. Zero context preserves
            # the input dimensions of the conversational GRU.
            return self.out(self.drop(self.gru(self.drop(torch.cat((emb,torch.zeros_like(emb)),dim=-1)))[0]))
    model=Net();opt=torch.optim.AdamW(model.parameters(),lr=.002)
    criterion=nn.CrossEntropyLoss(ignore_index=-100,reduction='sum')
    def run(rows,training):
        model.train(training);total=0.;count=0
        order=torch.randperm(len(rows)).tolist() if training else list(range(len(rows)))
        for start in range(0,len(order),8):
            items=[rows[i]['ids'] for i in order[start:start+8]]
            x=nn.utils.rnn.pad_sequence([torch.tensor(r[:-1]) for r in items],batch_first=True,padding_value=0)
            y=nn.utils.rnn.pad_sequence([torch.tensor(r[1:]) for r in items],batch_first=True,padding_value=-100)
            n=int((y!=-100).sum())
            with torch.set_grad_enabled(training):
                loss=criterion(model(x).transpose(1,2),y)
                if training:
                    opt.zero_grad();(loss/n).backward();nn.utils.clip_grad_norm_(model.parameters(),1.);opt.step()
            total+=loss.item();count+=n
        return total/count
    args.output.mkdir(parents=True,exist_ok=False)
    evaluated=bool(data['splits']['validation'])
    best=float('inf');best_epoch=0;curve=[];stale=0
    for epoch in range(1,args.epochs+1):
        a=run(data['splits']['train'],True);b=run(data['splits']['validation'],False) if evaluated else None
        if not math.isfinite(a) or (b is not None and not math.isfinite(b)):raise ValueError('Perda não finita.')
        print(f'epoch {epoch}: train={a:.4f} validation={b if evaluated else "indisponível"}',flush=True)
        curve.append(dict(epoch=epoch,train_nll=a,validation_nll=b))
        if not evaluated or b<best:
            best=b if evaluated else best;best_epoch=epoch;stale=0
            torch.save({'model':model.state_dict(),'epoch':epoch},args.output/'checkpoint.pt')
        else:stale+=1
        if stale>=4:break
    model.load_state_dict(torch.load(args.output/'checkpoint.pt',weights_only=True)['model'])
    test=run(data['splits']['test'],False) if evaluated else None
    weights=args.output/'weights.npz'
    np.savez_compressed(weights,**{k:v.detach().numpy() for k,v in model.state_dict().items()})
    meta=dict(format='eliza-pretrained-1',objective='causal-next-token',embedding=128,hidden=args.hidden,
              vocabulary=vocab.words,merges=vocab.merges,weights_sha256=sha(weights),dataset_sha256=sha(args.input),
              parameters=sum(p.numel() for p in model.parameters()),experimental=True)
    (args.output/'pretrained.json').write_text(json.dumps(meta,ensure_ascii=False),encoding='utf-8')
    report=dict(best_epoch=best_epoch,validation_nll=best if evaluated else None,test_nll=test,evaluation='independent' if evaluated else 'train-only',curve=curve,statistics=data['statistics'],
                parameters=meta['parameters'],objective=meta['objective'])
    (args.output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False),flush=True)

def load_metadata(folder):
    from studio.tokenizacao.bpe import ByteBPE
    meta=read_json(folder/'pretrained.json')
    weights=folder/'weights.npz'
    if meta.get('format')!='eliza-pretrained-1' or meta.get('embedding')!=128 or meta.get('hidden') not in (64,128,256,448):
        raise ValueError('Pré-treinamento incompatível.')
    if weights.stat().st_size>16_000_000 or sha(weights)!=meta['weights_sha256']:raise ValueError('Pesos inválidos.')
    return meta,ByteBPE(meta['vocabulary'],meta['merges'])

def initialize(model, folder, meta, vocab, hidden):
    import numpy as np
    import torch
    if hidden!=meta['hidden'] or vocab.words!=meta['vocabulary'] or vocab.merges!=meta['merges']:
        raise ValueError('O ajuste conversacional precisa do mesmo vocabulário e dimensão do pré-treino.')
    target=model.state_dict()
    with np.load(folder/'weights.npz',allow_pickle=False) as z:
        if set(z.files)!=set(target):raise ValueError('Tensores incompatíveis.')
        state={}
        for k,t in target.items():
            a=z[k]
            if tuple(a.shape)!=tuple(t.shape) or a.dtype!=np.float32 or not np.isfinite(a).all():raise ValueError('Tensor inválido: '+k)
            state[k]=torch.from_numpy(a.copy())
    model.load_state_dict(state)
