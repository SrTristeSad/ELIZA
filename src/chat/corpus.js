'use strict';
const {canonical}=require('../shared/text.js');

function makeCorpus(canonical,sources){
 const sourceIndex=new Map(sources.map(s=>[s.id,s]));
 const modes=['normal','romantico','flerte'],limit=10000;
 const stop=new Set('a o as os um uma de do da dos das em no na nos nas com para por e que eu voce me meu minha se seu sua isso esse essa'.split(' '));
 const words=s=>[...new Set(canonical(s).split(' ').filter(w=>w&&!stop.has(w)))];
 const protectedInput=/\b(nao|nunca|nem|sem|pare|chega|esqueca|lembre|registre|guarde|socorro|suicidio|morrer|matar|senha|cpf|diagnostico|medicamento)\b/;
 const privatePattern=/(?:[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b|(?:\+55\s*)?\(?\d{2}\)?[\s-]*9?\d{4}-?\d{4}\b)/;
 const fail=msg=>{throw new RangeError(msg);};
 function validate(rows,{reviewed=true}={}){
  if(!Array.isArray(rows)||rows.length>limit)fail('Corpus inválido ou acima de 10.000 pares.');
  const ids=new Set(),pairs=new Set(),out=[];
  for(const row of rows){
   if(!row||typeof row!=='object'||!modes.includes(row.mode)||!sourceIndex.has(row.source)||['excluded','pending'].includes(sourceIndex.get(row.source).status))fail('Modo ou origem inválida.');
   if(reviewed&&row.reviewed!==true)fail('Há pares ainda não revisados.');
   if(reviewed&&row.language!==undefined&&row.language!=='pt-BR')fail('Traduza o corpus para português antes da ativação.');
   if(row.translation!==undefined){const t=row.translation;if(!t||t.model!=='Helsinki-NLP/opus-mt-tc-big-en-pt'||t.revision!=='9f2863d'||t.from!=='en'||t.to!=='pt-BR'||row.language!=='pt-BR')fail('Metadados de tradução inválidos.');}
   for(const [key,max] of [['id',160],['group',160],['category',40],['prompt',500],['reply',1000]])if(typeof row[key]!=='string'||!row[key].trim()||row[key].length>max||/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(row[key]))fail('Campo inválido: '+key);
   if(!canonical(row.prompt)||!canonical(row.reply)||privatePattern.test(row.prompt+' '+row.reply))fail('Texto inválido ou possível dado pessoal.');
   if(ids.has(row.id))fail('ID duplicado: '+row.id);ids.add(row.id);
   const key=row.mode+'|'+canonical(row.prompt)+'|'+canonical(row.reply);
   if(pairs.has(key))continue;pairs.add(key);
   out.push({id:row.id,group:row.group,source:row.source,mode:row.mode,category:row.category,prompt:row.prompt.trim(),reply:row.reply.trim(),reviewed:row.reviewed===true,...(row.language?{language:row.language}:{}),...(row.translation?{translation:{model:row.translation.model,revision:row.translation.revision,from:row.translation.from,to:row.translation.to}}:{})});
  }
  return out;
 }
 function split(rows){
  // Connected components by source conversation AND normalized prompt prevent direct leakage.
  const parent=rows.map((_,i)=>i),owners=new Map();
  const root=i=>{while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i];}return i;};
  for(let i=0;i<rows.length;i++)for(const key of ['g:'+rows[i].source+':'+rows[i].group,'p:'+canonical(rows[i].prompt)]){if(owners.has(key))parent[root(i)]=root(owners.get(key));else owners.set(key,i);}
  const buckets={train:[],validation:[],test:[]};
  const hash=s=>{let h=2166136261;for(const c of s)h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0;};
  rows.forEach((r,i)=>{const n=hash(rows[root(i)].source+':'+rows[root(i)].group)%100;buckets[n<80?'train':n<90?'validation':'test'].push(r);});
  return buckets;
 }
 function create(input){
  const rows=validate(input),byMode=new Map(modes.map(m=>[m,{exact:new Map(),index:new Map()}]));
  for(const r of rows){
   const store=byMode.get(r.mode),key=canonical(r.prompt);if(!store.exact.has(key))store.exact.set(key,[]);store.exact.get(key).push(r);
   if(r.category==='conhecimento')continue;
   for(const word of words(r.prompt)){if(!store.index.has(word))store.index.set(word,[]);store.index.get(word).push(r);}
  }
  function find(prompt,mode='normal',adult=false,recent=[]){
   if(!modes.includes(mode)||(mode==='flerte'&&adult!==true)||typeof prompt!=='string'||prompt.length>500)return null;
   const key=canonical(prompt);if(!key||protectedInput.test(key))return null;
   const store=byMode.get(mode),exact=store.exact.get(key);
   const pick=arr=>arr.find(r=>!recent.includes(r.reply))||arr[0];
   if(exact?.length)return {...pick(exact),method:'corpus-exact',score:1};
   if(mode!=='normal'||prompt.includes('?'))return null;
   const q=words(key);if(q.length<3||q.length>12)return null;
   const candidates=new Set();for(const w of q)for(const r of store.index.get(w)||[])candidates.add(r);
   const hits=[];
   for(const r of candidates){const p=words(r.prompt),common=p.filter(w=>q.includes(w)).length,score=2*common/(p.length+q.length);if(common>=3&&common/q.length>=.8&&common/p.length>=.8&&score>=.85)hits.push({r,score});}
   hits.sort((a,b)=>b.score-a.score);
   if(!hits.length||hits[0].score-(hits.find(h=>canonical(h.r.prompt)!==canonical(hits[0].r.prompt))?.score||0)<.1)return null;
   return {...pick(hits.filter(h=>h.score===hits[0].score&&canonical(h.r.prompt)===canonical(hits[0].r.prompt)).map(h=>h.r)),method:'corpus-retrieval',score:hits[0].score};
  }
  return {find,size:rows.length};
 }
 return {validate,split,create,limit};
}

module.exports=makeCorpus(canonical,require('../../resources/corpus/corpus-sources.json'));
