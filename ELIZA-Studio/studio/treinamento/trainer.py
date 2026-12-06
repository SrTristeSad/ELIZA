"""Treinamento e avaliação experimental em CPU."""
import json, math
import numpy as np
from studio.tokenizacao.bpe import ByteBPE, normalize as normalize_bpe
from studio.runtime.model import PAD, UNK, BOS, SEP, EOS, digest, encode
from studio.exportacao.model import export_model

def train(args):
    import torch
    from torch import nn
    from studio.treinamento.hardware import settings,gru_class,probe
    from studio.treinamento.checkpoint import config,start,save_last,atomic_save
    from time import monotonic
    torch.set_num_threads(2); torch.manual_seed(42)
    request,device,device_name,batch_size=settings(args)
    if request!='cpu':probe(request)
    GRU=gru_class(request)
    data=json.loads(args.input.read_text(encoding='utf-8'))
    tr,va,te=(data[k] for k in ('train','validation','test'))
    evaluated=bool(va and te)
    allow_small=getattr(args,'allow_train_only',False)
    from studio.divisao.splitter import check_split
    check_split(data,allow_small)
    for row in tr+va+te:
        if row.get('mode')!='normal' or row.get('reviewed') is not True or row.get('category')=='conhecimento': raise ValueError('Only reviewed everyday dialogue')
    pretrained_meta=None
    if args.pretrained:
        from studio.treinamento.pretrain import load_metadata
        pretrained_meta,pretrained_vocab=load_metadata(args.pretrained)
        if args.hidden!=pretrained_meta['hidden']:raise ValueError('Use o mesmo --hidden do pré-treinamento.')
    if args.prepared:
        from studio.tokenizacao.prepared import load_prepared
        vocab=load_prepared(args.prepared,args.input,data,allow_small)
    elif args.pretrained:
        vocab=pretrained_vocab
    else:
        vocab=ByteBPE.fit([r[field] for r in tr for field in ('prompt','reply')],size=512,min_count=3)
    words=vocab.words
    for r in tr+va+te:
        if any(len(vocab.encode(r[field]))>160 for field in ('prompt','reply')):raise ValueError('Dialogue exceeds 160 subwords; split before training')
    class Net(nn.Module):
        def __init__(self):
            super().__init__();self.emb=nn.Embedding(len(words),128,padding_idx=PAD);self.gru=GRU(256,args.hidden,batch_first=True);self.out=nn.Linear(args.hidden,len(words));self.drop=nn.Dropout(.15)
        def forward(self,x):
            emb=self.emb(x)
            mask=((x==SEP).cumsum(dim=1)==0)&(x!=BOS)&(x!=PAD)
            context=(emb*mask.unsqueeze(-1)).sum(dim=1)/mask.sum(dim=1,keepdim=True).clamp(min=1)
            features=torch.cat((emb,context.unsqueeze(1).expand_as(emb)),dim=-1)
            return self.out(self.drop(self.gru(self.drop(features))[0]))
    model=Net()
    if args.pretrained:
        from studio.treinamento.pretrain import initialize
        initialize(model,args.pretrained,pretrained_meta,vocab,args.hidden)
    model.to(device)
    opt=torch.optim.AdamW(model.parameters(),lr=.002,foreach=False)
    def batch(rows,prompts=None):
        seq=[]; targets=[]
        for i,row in enumerate(rows):
            prompt=row['prompt'] if prompts is None else prompts[i]
            prefix=[BOS]+encode(prompt,vocab)+[SEP]; response=encode(row['reply'],vocab)+[EOS]; full=prefix+response
            seq.append(torch.tensor(full[:-1]));targets.append(torch.tensor([-100]*(len(prefix)-1)+response))
        return nn.utils.rnn.pad_sequence(seq,batch_first=True,padding_value=PAD).to(device),nn.utils.rnn.pad_sequence(targets,batch_first=True,padding_value=-100).to(device)
    lossfn=nn.CrossEntropyLoss(ignore_index=-100,reduction='none')
    def sequence_loss(x,y):
        values=lossfn(model(x).transpose(1,2),y).sum(dim=1)
        counts=(y!=-100).sum(dim=1)
        return values,counts
    def loss(rows,training):
        total=0.;n=0;model.train(training)
        order=torch.randperm(len(rows)).tolist() if training else list(range(len(rows)))
        tick=monotonic()
        for i in range(0,len(order),batch_size):
            items=[rows[j] for j in order[i:i+batch_size]];x,y=batch(items)
            with torch.set_grad_enabled(training):
                values,counts=sequence_loss(x,y); value=values.sum();count=int(counts.sum().detach().cpu());objective=value/count
                if training:
                    # Contrast mismatched prompts from different categories; do not train on held-out text.
                    negatives=[]; valid=[]
                    for j,row in enumerate(items):
                        other=next((items[(j+k)%len(items)] for k in range(1,len(items)) if items[(j+k)%len(items)]['category']!=row['category'] and items[(j+k)%len(items)]['prompt']!=row['prompt'] and items[(j+k)%len(items)]['reply']!=row['reply']),None)
                        negatives.append(other['prompt'] if other else row['prompt']);valid.append(other is not None)
                    if any(valid):
                        nx,ny=batch(items,negatives);wrong,ncounts=sequence_loss(nx,ny);m=torch.tensor(valid,dtype=torch.float32).to(device)
                        contrast=(torch.relu(.20+values/counts-wrong/ncounts)*m).sum()/sum(valid)
                        objective=objective+.35*contrast
                    opt.zero_grad();objective.backward();nn.utils.clip_grad_norm_(model.parameters(),1.,foreach=False);opt.step()
            total+=value.detach().cpu().item();n+=count
            if training and (i+batch_size>=len(order) or (i//batch_size+1)%50==0):
                print(f'lote {min(i+batch_size,len(order))}/{len(order)} | {n/max(monotonic()-tick,.001):.0f} tokens/s',flush=True)
        return total/n
    cfg=config(args,'dialogue',vocab,batch_size)
    previous,best,best_epoch,stale,curve=start(args,model,opt,cfg)
    for epoch in range(previous+1,args.epochs+1):
        a=loss(tr,True);b=loss(va,False) if evaluated else None;print(f'epoch {epoch}: train={a:.4f} validation={b if evaluated else "indisponível"}',flush=True)
        if not math.isfinite(a) or (b is not None and not math.isfinite(b)):raise ValueError('Perda não finita.')
        curve.append({'epoch':epoch,'train_nll':a,'validation_nll':b})
        if not evaluated or b<best:
            best=b if evaluated else best;best_epoch=epoch;stale=0
            atomic_save(args.output/'checkpoint.pt',{'model':model.state_dict(),'optimizer':opt.state_dict(),'epoch':epoch})
        else:stale+=1
        save_last(args,model,opt,cfg,epoch,best,best_epoch,stale,curve)
        if stale>=4:
            print('Early stopping after 4 non-improving epochs.',flush=True);break
    model.load_state_dict(torch.load(args.output/'checkpoint.pt',map_location='cpu',weights_only=True)['model']);model.eval()
    weights,meta,runtime=export_model(args.output,model,vocab,words,args.hidden,tr)
    with torch.no_grad():
        sample=(te or tr)[0];prompt=sample['prompt'];h,logits,context=runtime.start(prompt);prefix=[BOS]+encode(prompt,vocab)+[SEP];response=encode(sample['reply'],vocab)[:8]
        reference=model(torch.tensor([prefix+response]).to(device))[0].detach().cpu().numpy()
        np.testing.assert_allclose(logits,reference[len(prefix)-1],rtol=1e-4,atol=2e-5)
        for j,t in enumerate(response):
            h,logits=runtime.step(t,h,context);np.testing.assert_allclose(logits,reference[len(prefix)+j],rtol=1e-4,atol=2e-5)
    def eval_mix(alpha,rows,shuffle=False):
        total=0.;n=0;unknown=0;byte_count=0
        for i,row in enumerate(rows):
            prompt=rows[(i+1)%len(rows)]['prompt'] if shuffle else row['prompt']
            h,logits,context=runtime.start(prompt);history=[SEP];byte_count+=len(normalize_bpe(row['reply']).encode('utf-8'))
            for t in encode(row['reply'],vocab)+[EOS]:
                total-=math.log(max(runtime.probabilities(logits,history,alpha)[t],1e-30));n+=1;unknown+=t==UNK;history.append(t);h,logits=runtime.step(t,h,context)
        return {'nll':total/n,'tokens':n,'unknown_tokens':unknown,'bits_per_byte_including_eos':total/(max(1,byte_count)*math.log(2))}
    alphas=(0.,.15,.35,.65,1.)
    validation={str(a):eval_mix(a,va) for a in alphas} if evaluated else {}; selected=min(alphas,key=lambda a:validation[str(a)]['nll']) if evaluated else .35
    report={'architecture':'prompt-conditioned-gru-v3','parameters':meta['parameters'],'tokenizer':'byte-bpe','vocabulary_size':len(words),'splits':{k:len(data[k]) for k in data},'data_sha256':digest(args.input),'best_epoch':best_epoch,'epochs_run':len(curve),'curve':curve,'validation_nll':best if evaluated else None,'evaluation':'independent' if evaluated else 'train-only','validation_mix':validation,'selected_alpha':selected,'test':{str(a):eval_mix(a,te) for a in (0.,.35,1.)} if evaluated else None,'selected_test':eval_mix(selected,te) if evaluated else None,'shuffled_prompt_test':eval_mix(selected,te,True) if evaluated else None,'weights_bytes':weights.stat().st_size,'numpy_torch_parity':True,'samples':[{'prompt':r['prompt'],'generated':runtime.generate(r['prompt'],selected,42+i)} for i,r in enumerate(te[:5])]}
    report['prompt_sensitivity_nll_delta']=report['shuffled_prompt_test']['nll']-report['selected_test']['nll'] if evaluated else None
    report['reference_v2']={'data_sha256':'1ea1a6c400f05738f1148078f922703cf0aabca7710e145781a6eb4881daef34','selected_test_nll':4.0466439214713805,'prompt_sensitivity_nll_delta':0.0031499507951156}
    report['same_data_as_v2']=report['data_sha256']==report['reference_v2']['data_sha256']
    report.update(device=request,device_name=device_name,batch_size=batch_size)
    report['pretrained_sha256']=pretrained_meta['weights_sha256'] if pretrained_meta else None
    report['prepared_sha256']=digest(args.prepared) if args.prepared else None
    (args.output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
