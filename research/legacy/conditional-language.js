'use strict';
const {tokenize,detokenize}=require('./language.js');
const {canonical}=require('../../src/shared/text.js');

function makeConditional(tokenize,detokenize,canonical){
 const modes=['normal','romantico','flerte'],D=8,H=20,C=2;
 function seeded(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}
 const ignored=new Set('eu voce me um uma o a os as de da do das dos sobre com para e em no na quero vamos falar conversar estou algo algum alguma'.split(' '));
 const aliases=new Map([['diga','dizer'],['fala','dizer'],['fale','dizer'],['fofa','fofo']]);
 const promptWords=s=>[...new Set(canonical(s).split(' ').filter(w=>w&&!ignored.has(w)).map(w=>aliases.get(w)||w))];
 function pairs(groups,m){
  const pi=new Map(m.input.map((w,i)=>[w,i])),oi=new Map(m.output.map((w,i)=>[w,i]));
  return groups.flatMap(g=>g.prompts.flatMap(prompt=>g.answers.flatMap(answer=>{
   const p=promptWords(prompt).map(w=>pi.get(w)),seq=[0,0,...tokenize(answer).map(w=>oi.get(w)),1];
   return seq.slice(C).map((target,i)=>({p,ctx:seq.slice(i,i+C),target}));
  })));
 }
 function forward(m,p,ctx,temp=1){
  const pooled=Array.from({length:D},(_,j)=>p.reduce((s,i)=>s+m.pe[i][j],0)/Math.max(1,p.length));
  const x=[...pooled,...ctx.flatMap(i=>m.oe[i])];
  const h=m.bh.map((b,j)=>Math.tanh(x.reduce((s,v,i)=>s+v*m.w[i][j],b)));
  const z=m.bo.map((b,k)=>k===0?-Infinity:(b+h.reduce((s,v,j)=>s+v*m.u[j][k],0))/temp);
  const max=Math.max(...z),exp=z.map(v=>Math.exp(v-max)),sum=exp.reduce((a,b)=>a+b,0);
  return {x,h,p:exp.map(v=>v/sum)};
 }
 function evaluate(m,rows){let loss=0;for(const row of rows)loss-=Math.log(Math.max(1e-12,forward(m,row.p,row.ctx).p[row.target]));return loss/rows.length;}
 function train(groups,{epochs=45,seed=31,rate=.065}={}){
  const input=[...new Set(groups.flatMap(g=>g.prompts.flatMap(promptWords)))].sort(),output=['<BOS>','<EOS>',...new Set(groups.flatMap(g=>g.answers.flatMap(tokenize)))];
  const r=seeded(seed),init=()=>.3*(2*r()-1),mat=(a,b)=>Array.from({length:a},()=>Array.from({length:b},init));
  const m={version:1,input,output,pe:mat(input.length,D),oe:mat(output.length,D),w:mat(D*(C+1),H),bh:Array(H).fill(0),u:mat(H,output.length),bo:Array(output.length).fill(0)};
  const rows=pairs(groups,m),before=evaluate(m,rows);
  for(let ep=0;ep<epochs;ep++){
   for(let i=rows.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[rows[i],rows[j]]=[rows[j],rows[i]];}
   for(const row of rows){
    const {x,h,p}=forward(m,row.p,row.ctx);p[row.target]-=1;
    const dh=h.map((v,j)=>(1-v*v)*p.reduce((s,g,k)=>s+g*m.u[j][k],0));
    const dx=x.map((_,i)=>dh.reduce((s,g,j)=>s+g*m.w[i][j],0));
    for(let j=0;j<H;j++){for(let k=1;k<p.length;k++)m.u[j][k]-=rate*p[k]*h[j];m.bh[j]-=rate*dh[j];}
    for(let k=1;k<p.length;k++)m.bo[k]-=rate*p[k];
    for(let i=0;i<x.length;i++)for(let j=0;j<H;j++)m.w[i][j]-=rate*x[i]*dh[j];
    for(const i of row.p)for(let j=0;j<D;j++)m.pe[i][j]-=rate*dx[j]/row.p.length;
    for(let i=0;i<C;i++)for(let j=0;j<D;j++)m.oe[row.ctx[i]][j]-=rate*dx[D*(i+1)+j];
   }
  }
  m.training={epochs,seed,positions:rows.length,before,after:evaluate(m,rows)};return m;
 }
 function trainAll(data,opts){return Object.fromEntries(modes.map((mode,i)=>[mode,train(data.filter(g=>g.mode===mode),{...opts,seed:(opts?.seed??31)+i})]));}
 function create(data,models){
  function match(prompt,mode='normal',adult=false){
   if(typeof prompt!=='string'||prompt.length>500)return null;
   const input=canonical(prompt);
   if(!input||/\b(nao|nunca|nem|sem|mas|porem|pare|chega|esqueca|lembre)\b/.test(input))return null;
   const q=promptWords(prompt),set=new Set(q);
   if(q.length===0)return null;
   if(q.length===1&&!/^(?:(?:eu )?(?:quero|vamos|estou) |me |fala |mande |manda )/.test(input)&&!data.some(g=>g.prompts.some(p=>canonical(p)===input)))return null;
   const selected=modes.includes(mode)&&!(mode==='flerte'&&adult!==true)?mode:'normal';
   const choices=data.filter(g=>g.mode===selected).map(g=>{
    let score=0;
    for(const example of g.prompts){const p=promptWords(example),n=p.filter(t=>set.has(t)).length;if(n>=1)score=Math.max(score,2*n/(p.length+q.length));}
    return {g,score};
   }).sort((a,b)=>b.score-a.score);
   if(!choices.length||choices[0].score<.66||choices[0].score-(choices[1]?.score||0)<.12)return null;
   return choices[0].g;
  }
  function context(m,prompt){const index=new Map(m.input.map((w,i)=>[w,i]));return promptWords(prompt).filter(w=>index.has(w)).map(w=>index.get(w));}
  function score(m,p,answer){
   const index=new Map(m.output.map((w,i)=>[w,i])),seq=[0,0,...tokenize(answer).map(w=>index.get(w)),1];
   let loss=0;for(let i=C;i<seq.length;i++)loss-=Math.log(Math.max(1e-12,forward(m,p,seq.slice(i-C,i)).p[seq[i]]));
   return -loss/(seq.length-C);
  }
  function rank({prompt,mode='normal',adult=false},expected,recent=[]){
   const g=match(prompt,mode,adult);if(!g||g.intent!==expected)return null;
   const m=models[g.mode],p=context(m,prompt);if(p.length<1)return null;
   const available=g.answers.filter(a=>!recent.includes(a));const pool=available.length?available:g.answers;
   const ranked=pool.map(text=>({text,score:score(m,p,text)})).sort((a,b)=>b.score-a.score);
   return {...ranked[0],intent:g.intent,method:'neural-dialogue-ranked'};
  }
  function generate({prompt,mode='normal',adult=false,temperature=1}={},rng=Math.random){
   if(typeof prompt!=='string'||!prompt.trim()||prompt.length>500)throw new RangeError('Informe uma mensagem de até 500 caracteres.');
   if(typeof temperature!=='number'||!Number.isFinite(temperature)||temperature<.5||temperature>1.5)throw new RangeError('Temperatura inválida.');
   const g=match(prompt,mode,adult),fail=reason=>({text:null,method:'conditional-neural',reason});
   if(!g)return fail('Mensagem fora do repertório experimental.');
   const m=models[g.mode],p=context(m,prompt);if(p.length<1)return fail('Vocabulário insuficiente.');
   for(let attempt=0;attempt<30;attempt++){
    let ctx=[0,0],words=[],ended=false;
    for(let i=0;i<25;i++){
     const probs=forward(m,p,ctx,temperature).p,top=probs.map((v,k)=>({v,k})).filter(x=>x.k>0&&x.v>0).sort((a,b)=>b.v-a.v).slice(0,3);
     let draw=rng()*top.reduce((s,x)=>s+x.v,0),next=top.at(-1).k;
     for(const x of top){draw-=x.v;if(draw<0){next=x.k;break;}}
     if(next===1){ended=true;break;}
     words.push(m.output[next]);ctx=[ctx[1],next];
    }
    if(!ended||words.length<6||words.length>24||!['.','?','!'].includes(words.at(-1))||words.some((w,i)=>i>0&&w===words[i-1]))continue;
    const text=detokenize(words);
    return {text,topic:g.intent,novel:!data.filter(x=>x.mode===g.mode).flatMap(x=>x.answers).some(a=>detokenize(tokenize(a))===text),method:'conditional-neural'};
   }
   return fail('A rede não produziu uma sequência completa.');
  }
  function adapt(result,state,request){
   if(request.experimental!==true||!['pattern','association','neural'].includes(result.method))return result;
   if(result.composed&&result.profile&&result.profile!=='equilibrada')return result;
   if(result.composed&&(state.facts?.preferences||[]).some(p=>p.likes===true&&typeof p.value==='string'&&canonical(p.value)&&(' '+canonical(result.reply)+' ').includes(' '+canonical(p.value)+' ')))return result;
   const past=(state.history||[]).slice(-5,-1).map(t=>t.reply);
   const chosen=rank({prompt:request.message,mode:request.mode,adult:request.adult},result.intent,past);
   if(!chosen)return result;
   const next={...result,reply:chosen.text,method:chosen.method,composed:false,confidence:null};
   const last=state.history?.at(-1);if(last){last.reply=next.reply;last.method=next.method;last.composed=false;}
   return next;
  }
  return {generate,rank,match,adapt};
 }
 return {trainAll,create,forward,seeded};
}

module.exports=makeConditional(tokenize,detokenize,canonical);
