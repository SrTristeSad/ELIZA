"""Explicit device selection. No automatic fallback to a different device."""
import json
import re
import warnings

def devices():
    import torch
    out=[{'id':'cpu','name':'CPU'}]
    try:
        if hasattr(torch,'xpu') and torch.xpu.is_available():
            out.extend({'id':f'xpu:{i}','name':torch.xpu.get_device_name(i)} for i in range(torch.xpu.device_count()))
    except (RuntimeError,OSError):pass
    try:
        import torch_directml as dml
        if dml.is_available():
            out.extend({'id':f'directml:{i}','name':dml.device_name(i)} for i in range(dml.device_count()))
    except (ImportError,RuntimeError,OSError,AttributeError):pass
    return out

def select(request='cpu'):
    import torch
    if request=='cpu':return torch.device('cpu'),'CPU'
    if not isinstance(request,str) or not re.fullmatch(r'(?:xpu|directml):\d{1,2}',request):
        raise ValueError('Selecione CPU ou uma GPU explícita da lista de hardware.')
    available={r['id']:r['name'] for r in devices()}
    if request not in available:raise ValueError('GPU indisponível. Verifique driver e instalação do backend. CPU não será usada automaticamente.')
    backend,index=request.split(':');index=int(index)
    if backend=='xpu':device=torch.device('xpu',index)
    else:
        import torch_directml as dml
        # DirectML can warn about unsupported operators falling back to CPU.
        # Treat reported fallback as an error, rather than silently continuing.
        warnings.filterwarnings('error',message=r'(?i).*fall.*back.*cpu.*')
        device=dml.device(index)
    return device,available[request]

def gru_class(request):
    from torch import nn
    if not request.startswith('directml:'):return nn.GRU
    import torch
    from torch.nn import functional as F
    class PortableGRU(nn.GRU):
        """Unfused GRU with PyTorch-compatible r,z,n weights."""
        def forward(self,x,hx=None):
            if self.num_layers!=1 or self.bidirectional or not self.batch_first:
                raise ValueError('GRU portátil requer uma camada, batch_first.')
            h=x.new_zeros((x.shape[0],self.hidden_size)) if hx is None else hx[0]
            projected=F.linear(x,self.weight_ih_l0,self.bias_ih_l0)
            states=[]
            for i in range(x.shape[1]):
                ir,iz,inn=projected[:,i,:].chunk(3,-1)
                hr,hz,hn=F.linear(h,self.weight_hh_l0,self.bias_hh_l0).chunk(3,-1)
                r=torch.sigmoid(ir+hr);z=torch.sigmoid(iz+hz)
                n=torch.tanh(inn+r*hn)
                h=n+z*(h-n);states.append(h)
            return torch.stack(states,dim=1),h.unsqueeze(0)
    return PortableGRU

def settings(args):
    request=getattr(args,'device','cpu')
    batch=getattr(args,'batch',8)
    if type(batch)!=int or batch not in (1,2,4,8,16,32):raise ValueError('Lote inválido.')
    device,name=select(request)
    print(f'Dispositivo: {request} | {name} | lote {batch}',flush=True)
    return request,device,name,batch

def probe(request):
    import torch
    device,name=select(request)
    # Representative small forward, backward, and optimizer update.
    gru=gru_class(request)(8,8,batch_first=True).to(device)
    emb=torch.nn.Embedding(16,8).to(device)
    out=torch.nn.Linear(8,16).to(device)
    params=list(gru.parameters())+list(emb.parameters())+list(out.parameters())
    opt=torch.optim.AdamW(params,lr=.002,foreach=False)
    x=torch.tensor([[1,2,3],[4,5,6]],dtype=torch.long).to(device)
    y=torch.tensor([[2,3,4],[5,6,7]],dtype=torch.long).to(device)
    prediction=out(gru(emb(x))[0])
    loss=torch.nn.functional.cross_entropy(prediction.transpose(1,2),y)
    loss.backward();opt.step()
    if not torch.isfinite(loss.detach().cpu()).item():raise ValueError('Perda não finita no teste.')
    return {'id':request,'name':name,'probe':'forward-backward-optimizer','loss':float(loss.detach().cpu())}
