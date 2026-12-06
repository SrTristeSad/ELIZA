'use strict';

function makeNeural(canonical,lexicon){
 const synonyms=new Map();for(const group of lexicon.groups){for(const word of group)synonyms.set(canonical(word),canonical(group[0]));}
 const stop=new Set(lexicon.stopWords);
 function tokens(text){return [...new Set(canonical(text).split(' ').filter(w=>w&&!stop.has(w)).map(w=>synonyms.get(w)||w))];}
 function rng(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}
 function forward(model,indices){
  const h=model.b1.map((b,j)=>Math.tanh(indices.reduce((a,i)=>a+model.w1[i][j],b)));
  const z=model.b2.map((b,k)=>h.reduce((a,v,j)=>a+v*model.w2[j][k],b));
  const max=Math.max(...z),exp=z.map(v=>Math.exp(v-max)),sum=exp.reduce((a,b)=>a+b,0);
  return {h,p:exp.map(v=>v/sum)};
 }
 function train(dialogues,corpus,{hidden=24,epochs=120,seed=42,rate=0.035}={}){
  const allowed=new Set(lexicon.fuzzyIntents);
  const examples=new Map();
  function add(label,text){
   const t=tokens(text);if(!t.length)return;
   const key=t.slice().sort().join(' ');
   const prev=examples.get(key);
   if(prev&&prev.label!==label){examples.set(key,{label:'desconhecido',t});return;}
   examples.set(key,{label,t});
  }
  for(const d of dialogues)if(!d.mode&&allowed.has(d.intent))for(const p of d.patterns)if(!/\b(nao|nunca|nem|sem)\b/.test(canonical(p)))add(d.intent,p);
  for(const [label,rows] of Object.entries(corpus))if(label==='desconhecido'||allowed.has(label))for(const row of rows)add(label,row);
  const rows=[...examples.values()],labels=[...new Set(rows.map(x=>x.label))].sort(),vocab=[...new Set(rows.flatMap(x=>x.t))].sort();
  const index=new Map(vocab.map((w,i)=>[w,i])), random=rng(seed), init=()=> (random()*2-1)*0.12;
  const model={version:1,labels,vocab,hidden,w1:vocab.map(()=>Array.from({length:hidden},init)),b1:Array(hidden).fill(0),w2:Array.from({length:hidden},()=>labels.map(init)),b2:labels.map(()=>0),training:{examples:rows.length,epochs,seed}};
  const data=rows.map(r=>({indices:r.t.map(t=>index.get(t)),y:labels.indexOf(r.label)}));
  for(let epoch=0;epoch<epochs;epoch++){
   for(let i=data.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[data[i],data[j]]=[data[j],data[i]];}
   for(const {indices,y} of data){
    const {h,p}=forward(model,indices);p[y]-=1;
    const dh=h.map((v,j)=>(1-v*v)*p.reduce((a,g,k)=>a+g*model.w2[j][k],0));
    for(let j=0;j<hidden;j++){for(let k=0;k<labels.length;k++)model.w2[j][k]-=rate*p[k]*h[j];model.b1[j]-=rate*dh[j];}
    for(let k=0;k<labels.length;k++)model.b2[k]-=rate*p[k];
    for(const i of indices)for(let j=0;j<hidden;j++)model.w1[i][j]-=rate*dh[j];
   }
  }
  return model;
 }
 function classifier(model,{threshold=0.78,margin=0.35,minCoverage=0.6}={}){
  const index=new Map(model.vocab.map((w,i)=>[w,i]));
  function predict(text){
   const input=canonical(text), words=tokens(input);
   if(/\b(nao|nunca|nem|sem)\b/.test(input)||String(text).includes('?')||words.length<2||words.length>12)return null;
   const indices=words.filter(w=>index.has(w)).map(w=>index.get(w));
   if(indices.length<2||indices.length/words.length<minCoverage)return null;
   const {p}=forward(model,indices);
   const ranks=p.map((score,i)=>({label:model.labels[i],score})).sort((a,b)=>b.score-a.score);
   if(ranks[0].label==='desconhecido'||ranks[0].score<threshold||ranks[0].score-ranks[1].score<margin)return null;
   return {label:ranks[0].label,score:ranks[0].score};
  }
  return {predict};
 }
 return {train,classifier};
}

module.exports={makeNeural};
