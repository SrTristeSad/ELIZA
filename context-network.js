'use strict';

function createContextNetwork(){
 const labels=['question','suggestion','memory','term'],N=7,H=10;
 function vector(x){return [x.suggest?1:0,x.term?1:0,x.memory?1:0,x.lastQuestion?1:0,Math.min(3,x.depth||0)/3,x.profile==='direta'?1:0,x.profile==='brincalhona'?1:0];}
 function forward(m,x){
  const h=m.bh.map((b,j)=>Math.tanh(x.reduce((s,v,i)=>s+v*m.w[i][j],b)));
  const z=m.bo.map((b,k)=>h.reduce((s,v,j)=>s+v*m.u[j][k],b)),max=Math.max(...z),e=z.map(v=>Math.exp(v-max)),sum=e.reduce((a,b)=>a+b,0);
  return {h,p:e.map(v=>v/sum)};
 }
 function dataset(){
  const rows=[];
  for(const suggest of [false,true])for(const term of [false,true])for(const memory of [false,true])for(const lastQuestion of [false,true])for(const depth of [1,2,3])for(const profile of ['equilibrada','direta','brincalhona']){
   const features={suggest,term,memory,lastQuestion,depth,profile};
   const label=term?'term':memory?'memory':suggest||lastQuestion||profile==='direta'||depth>=2?'suggestion':'question';
   rows.push({features,label});
  }
  return rows;
 }
 function train({epochs=100,seed=2028,rate=.07}={}){
  let s=seed;const r=()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296;},init=()=>.35*(r()*2-1),mat=(n,m)=>Array.from({length:n},()=>Array.from({length:m},init));
  const model={version:1,labels,w:mat(N,H),bh:Array(H).fill(0),u:mat(H,labels.length),bo:Array(labels.length).fill(0)};
  const rows=dataset().map(row=>({x:vector(row.features),y:labels.indexOf(row.label)}));
  const loss=()=>rows.reduce((a,row)=>a-Math.log(Math.max(1e-12,forward(model,row.x).p[row.y])),0)/rows.length;
  const before=loss();
  for(let ep=0;ep<epochs;ep++){
   for(let i=rows.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[rows[i],rows[j]]=[rows[j],rows[i]];}
   for(const {x,y} of rows){
    const {h,p}=forward(model,x);p[y]-=1;
    const dh=h.map((v,j)=>(1-v*v)*p.reduce((a,g,k)=>a+g*model.u[j][k],0));
    for(let j=0;j<H;j++){for(let k=0;k<labels.length;k++)model.u[j][k]-=rate*h[j]*p[k];model.bh[j]-=rate*dh[j];}
    for(let k=0;k<labels.length;k++)model.bo[k]-=rate*p[k];
    for(let i=0;i<N;i++)for(let j=0;j<H;j++)model.w[i][j]-=rate*x[i]*dh[j];
   }
  }
  model.training={epochs,seed,examples:rows.length,before,after:loss(),accuracy:rows.filter(row=>{const p=forward(model,row.x).p;return p.indexOf(Math.max(...p))===row.y;}).length/rows.length};
  return model;
 }
 function predict(model,features){const {p}=forward(model,vector(features));return labels.map((label,i)=>({label,score:p[i]})).sort((a,b)=>b.score-a.score);}
 return {train,predict,dataset};
}

module.exports=createContextNetwork();
