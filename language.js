'use strict';

function tokenize(text){
 return String(text).normalize('NFC').toLocaleLowerCase('pt-BR').match(/[\p{L}\p{N}]+(?:[-’'][\p{L}\p{N}]+)*|[.,!?;:]/gu)||[];
}

function detokenize(tokens){
 const text=tokens.join(' ').replace(/\s+([.,!?;:])/g,'$1');
 return text.charAt(0).toLocaleUpperCase('pt-BR')+text.slice(1);
}

function makeLanguage(corpus){
 const BOS='\u0002',EOS='\u0003',modes={cotidiano:'normal',criatividade:'normal',tecnologia:'normal',romance:'romantico',flerte:'flerte'};
 const models=new Map();
 const key=(a,b)=>JSON.stringify([a,b]);
 for(const [topic,required] of Object.entries(modes)){
  const rows=corpus[topic];if(!Array.isArray(rows)||!rows.length)throw Error('Corpus ausente: '+topic);
  const transitions=new Map(),vocabulary=new Set(),originals=new Set();
  let tokens=0;
  for(const row of rows){
   const words=tokenize(row);if(words.length<4||words.length>40||!/[.!?]/.test(words.at(-1)))throw Error('Frase de treino inválida: '+topic);
   const sequence=[BOS,BOS,...words,EOS];tokens+=words.length;
   originals.add(detokenize(words));for(const w of words)vocabulary.add(w);
   for(let i=2;i<sequence.length;i++){
    const k=key(sequence[i-2],sequence[i-1]);if(!transitions.has(k))transitions.set(k,new Map());
    const next=transitions.get(k),w=sequence[i];next.set(w,(next.get(w)||0)+1);
   }
  }
  models.set(topic,{required,transitions,vocabulary,originals,tokens,rows:rows.length});
 }
 function available(mode='normal',adult=false){
  if(!['normal','romantico','flerte'].includes(mode)||(mode==='flerte'&&adult!==true))mode='normal';
  return [...models].filter(([,m])=>m.required==='normal'||m.required===mode||(mode==='flerte'&&m.required==='romantico')).map(([topic,m])=>({topic,sentences:m.rows,vocabulary:m.vocabulary.size,tokens:m.tokens,contexts:m.transitions.size}));
 }
 function generate({topic='cotidiano',mode='normal',adult=false,temperature=1,novel=true}={},rng=Math.random){
  if(typeof topic!=='string'||!available(mode,adult).some(x=>x.topic===topic))throw new RangeError('Tema indisponível neste modo.');
  if(typeof temperature!=='number'||!Number.isFinite(temperature)||temperature<0.5||temperature>1.5)throw new RangeError('Temperatura deve estar entre 0,5 e 1,5.');
  if(typeof novel!=='boolean')throw new RangeError('Opção de novidade inválida.');
  const m=models.get(topic);
  for(let attempt=0;attempt<40;attempt++){
   let a=BOS,b=BOS,words=[],ended=false;
   const visited=new Map();
   for(let i=0;i<40;i++){
    const k=key(a,b),options=m.transitions.get(k);
    if(!options)break;
    visited.set(k,(visited.get(k)||0)+1);if(visited.get(k)>2)break;
    const entries=[...options].map(([token,count])=>[token,Math.pow(count,1/temperature)]);
    let draw=rng()*entries.reduce((sum,x)=>sum+x[1],0),next=entries.at(-1)[0];
    for(const [token,weight] of entries){draw-=weight;if(draw<0){next=token;break;}}
    if(next===EOS){ended=true;break;}
    words.push(next);a=b;b=next;
   }
   if(!ended||words.length<4||!['.','!','?'].includes(words.at(-1)))continue;
   // The bundled corpus uses one modal verb per sentence. Reject incomplete or repeated-clause paths.
   const wordCount=words.filter(w=>/[\p{L}\p{N}]/u.test(w)).length;
   if(wordCount<6||wordCount>20||words.filter(w=>w==='pode'||w==='podem').length!==1)continue;
   const text=detokenize(words),isNovel=!m.originals.has(text);
   if(novel&&!isNovel)continue;
   return {text,topic,novel:isNovel,wordCount,method:'trigram'};
  }
  return {text:null,topic,novel:false,method:'trigram',reason:'Nenhuma frase válida encontrada nesta tentativa.'};
 }
 return {available,generate};
}

module.exports={tokenize,detokenize,makeLanguage};
