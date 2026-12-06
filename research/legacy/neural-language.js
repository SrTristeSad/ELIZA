'use strict';
const {tokenize,detokenize}=require('./language.js');

function createNeuralLanguage(tokenize,detokenize){
 const BOS='<BOS>',EOS='<EOS>',width=3,embeddingSize=8,hiddenSize=24;
 const modes={cotidiano:'normal',criatividade:'normal',tecnologia:'normal',romance:'romantico',flerte:'flerte'};
 function seeded(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}
 function examples(rows,vocab){
  const ids=new Map(vocab.map((w,i)=>[w,i]));
  return rows.flatMap(row=>{
   const seq=[0,0,0,...tokenize(row).map(w=>ids.get(w)),1];
   return seq.slice(width).map((target,i)=>({context:seq.slice(i,i+width),target}));
  });
 }
 function forward(model,context,temperature=1){
  const x=context.flatMap(i=>model.emb[i]);
  const h=model.bh.map((b,j)=>Math.tanh(x.reduce((sum,v,i)=>sum+v*model.wh[i][j],b)));
  const logits=model.bo.map((b,k)=>k===0?-Infinity:h.reduce((sum,v,j)=>sum+v*model.wo[j][k],b)/temperature);
  const max=Math.max(...logits),p=logits.map(v=>Math.exp(v-max)),sum=p.reduce((a,b)=>a+b,0);
  return {x,h,p:p.map(v=>v/sum)};
 }
 function evaluate(model,rows){
  const data=examples(rows,model.vocab);
  let loss=0,correct=0,known=0;
  for(const row of data){
   if(!Number.isInteger(row.target)||row.context.some(i=>!Number.isInteger(i)))continue;
   const {p}=forward(model,row.context);
   loss-=Math.log(Math.max(1e-12,p[row.target]));
   if(p.indexOf(Math.max(...p))===row.target)correct++;
   known++;
  }
  return {tokens:data.length,evaluated:known,loss:known?loss/known:null,perplexity:known?Math.exp(loss/known):null,accuracy:known?correct/known:null};
 }
 function train(rows,{epochs=90,seed=2027,rate=0.055}={}){
  const vocab=[BOS,EOS,...new Set(rows.flatMap(tokenize))].slice(0,10000);
  if(vocab.length<4)throw new RangeError('Corpus insuficiente.');
  const rng=seeded(seed),init=()=>0.35*(rng()*2-1),matrix=(a,b)=>Array.from({length:a},()=>Array.from({length:b},init));
  const model={version:1,width,embeddingSize,hiddenSize,vocab,emb:matrix(vocab.length,embeddingSize),wh:matrix(width*embeddingSize,hiddenSize),bh:Array(hiddenSize).fill(0),wo:matrix(hiddenSize,vocab.length),bo:Array(vocab.length).fill(0)};
  const data=examples(rows,vocab);
  const before=evaluate(model,rows);
  for(let epoch=0;epoch<epochs;epoch++){
   for(let i=data.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[data[i],data[j]]=[data[j],data[i]];}
   for(const {context,target} of data){
    const {x,h,p}=forward(model,context);p[target]-=1;
    const dh=h.map((v,j)=>(1-v*v)*p.reduce((s,g,k)=>s+g*model.wo[j][k],0));
    const dx=x.map((_,i)=>dh.reduce((s,g,j)=>s+g*model.wh[i][j],0));
    for(let j=0;j<hiddenSize;j++){for(let k=1;k<vocab.length;k++)model.wo[j][k]-=rate*h[j]*p[k];model.bh[j]-=rate*dh[j];}
    for(let k=1;k<vocab.length;k++)model.bo[k]-=rate*p[k];
    for(let i=0;i<x.length;i++){for(let j=0;j<hiddenSize;j++)model.wh[i][j]-=rate*x[i]*dh[j];model.emb[context[Math.floor(i/embeddingSize)]][i%embeddingSize]-=rate*dx[i];}
   }
  }
  model.training={epochs,seed,rate,before,after:evaluate(model,rows)};
  return model;
 }
 function trainAll(corpus,opts){return Object.fromEntries(Object.keys(modes).map((topic,i)=>[topic,train(corpus[topic],{...opts,seed:(opts?.seed||2027)+i})]));}
 function create(corpus,models){
  function available(mode='normal',adult=false){
   if(!['normal','romantico','flerte'].includes(mode)||(mode==='flerte'&&adult!==true))mode='normal';
   return Object.entries(modes).filter(([,required])=>required==='normal'||required===mode||(mode==='flerte'&&required==='romantico')).map(([topic])=>topic);
  }
  const originals=Object.fromEntries(Object.keys(modes).map(topic=>[topic,new Set(corpus[topic].map(row=>detokenize(tokenize(row))))]));
  function generate({topic='cotidiano',mode='normal',adult=false,temperature=1,novel=true}={},rng=Math.random){
   if(!available(mode,adult).includes(topic))throw new RangeError('Tema indisponível neste modo.');
   if(typeof temperature!=='number'||!Number.isFinite(temperature)||temperature<0.5||temperature>1.5)throw new RangeError('Temperatura deve estar entre 0,5 e 1,5.');
   if(typeof novel!=='boolean')throw new RangeError('Opção de novidade inválida.');
   const model=models[topic];if(!model||model.version!==1)throw Error('Modelo neural indisponível.');
   for(let attempt=0;attempt<50;attempt++){
    let context=[0,0,0],words=[],ended=false;
    for(let i=0;i<32;i++){
     const {p}=forward(model,context,temperature);
     // Limit to the five highest-scoring tokens; no trigram lookup.
     const candidates=p.map((v,k)=>({v,k})).filter(x=>x.k!==0&&x.v>0).sort((a,b)=>b.v-a.v).slice(0,5);
     let draw=rng()*candidates.reduce((s,c)=>s+c.v,0),next=candidates.at(-1).k;
     for(const c of candidates){draw-=c.v;if(draw<0){next=c.k;break;}}
     if(next===1){ended=true;break;}
     words.push(model.vocab[next]);context=[...context.slice(1),next];
    }
    const wordCount=words.filter(w=>/[\p{L}\p{N}]/u.test(w)).length;
    if(!ended||words.at(-1)!=='.'||words.filter(w=>w==='.').length!==1||wordCount<6||wordCount>20||words.filter(w=>w==='pode'||w==='podem').length!==1)continue;
    if(words.some((w,i)=>i>0&&w===words[i-1]))continue;
    const text=detokenize(words),isNovel=!originals[topic].has(text);
    if(novel&&!isNovel)continue;
    return {text,topic,novel:isNovel,wordCount,method:'neural-language'};
   }
   return {text:null,topic,novel:false,method:'neural-language',reason:'Nenhuma frase válida encontrada nesta tentativa.'};
  }
  return {generate,available};
 }
 return {train,trainAll,evaluate,create,seeded,forward};
}

module.exports=createNeuralLanguage(tokenize,detokenize);
