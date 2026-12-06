'use strict';
const {canonical}=require('../../src/shared/text.js');
const {tokenize}=require('./language.js');

function makeDataset(canonical,tokenize,dialogues){
 const modes=["normal","romantico","flerte"];
 const protectedIntents=new Set(["limite","pausa_conversa","identidade","privacidade","capacidade","sentimentos_ia","tristeza","ansiedade","raiva","critica","desculpa","ajuda","curiosidade"]);
 const allowed=new Map(dialogues.filter(d=>!protectedIntents.has(d.intent)).map(d=>[d.intent,d.mode||"normal"]));
 const limits={groups:80,prompts:80,answers:30,pairs:3000,positions:45000,bytes:262144,vocabulary:2000};
 function fail(message){throw new RangeError(message);}
 function clean(value,max,label){if(typeof value!=="string"||!value.trim()||value.length>max||!canonical(value)||/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(value))fail(label+" inválido");return value.trim();}
 function validate(groups){
  if(!Array.isArray(groups)||!groups.length||groups.length>limits.groups)fail("Informe uma lista de 1 a "+limits.groups+" grupos.");
  const seen=new Set(),owners=new Map(),out=[],vocab=new Set();let pairs=0,positions=0;
  for(const g of groups){
   if(!g||typeof g!=="object"||Array.isArray(g))fail("Grupo inválido.");
   if(!modes.includes(g.mode)||allowed.get(g.intent)!==g.mode)fail("Intenção ou modo não permitido: "+String(g.intent));
   const key=g.mode+":"+g.intent;if(seen.has(key))fail("Grupo duplicado: "+key);seen.add(key);
   const unique=(rows,max,chars,label)=>{
    if(!Array.isArray(rows)||!rows.length||rows.length>max)fail("Quantidade inválida em "+label+" ("+key+").");
    const map=new Map();for(const row of rows){const value=clean(row,chars,label);const normalized=canonical(value);if(!map.has(normalized))map.set(normalized,value);}return [...map.values()];
   };
   const prompts=unique(g.prompts,limits.prompts,500,"Mensagem"),answers=unique(g.answers,limits.answers,300,"Resposta");
   for(const prompt of prompts){
    const pkey=g.mode+":"+canonical(prompt),prior=owners.get(pkey);if(prior&&prior!==g.intent)fail("Mensagem ambígua entre "+prior+" e "+g.intent+": "+prompt);owners.set(pkey,g.intent);
   }
   for(const answer of answers){const tokens=tokenize(answer);if(tokens.length>24||![".","?","!"].includes(tokens.at(-1)))fail("Resposta deve ter até 24 tokens e pontuação final: "+answer);for(const t of tokens)vocab.add(t);}
   pairs+=prompts.length*answers.length;
   positions+=prompts.length*answers.reduce((n,a)=>n+tokenize(a).length+1,0);
   out.push({intent:g.intent,mode:g.mode,prompts,answers});
  }
  if(pairs>limits.pairs||positions>limits.positions||vocab.size>limits.vocabulary)fail("Dataset excede os limites do treinamento local.");
  return {groups:out,stats:{groups:out.length,prompts:out.reduce((n,g)=>n+g.prompts.length,0),answers:out.reduce((n,g)=>n+g.answers.length,0),pairs,positions,vocabulary:vocab.size}};
 }
 function merge(...sets){
  const map=new Map();
  for(const rows of sets)for(const g of validate(rows).groups){const key=g.mode+":"+g.intent,prev=map.get(key);if(prev){prev.prompts.push(...g.prompts);prev.answers.push(...g.answers);}else map.set(key,{...g,prompts:[...g.prompts],answers:[...g.answers]});}
  for(const g of map.values()){for(const k of ["prompts","answers"])g[k]=[...new Map(g[k].map(v=>[canonical(v),v])).values()];}
  return validate([...map.values()]);
 }
 function evaluate(lab,groups,rows){
  const known=new Set(groups.flatMap(g=>g.prompts.map(p=>g.mode+":"+canonical(p))));
  const results=rows.map(row=>{
   const overlap=known.has(row.mode+":"+canonical(row.prompt));
   const predicted=lab.match(row.prompt,row.mode,true)?.intent||null;
   return {...row,predicted,overlap,correct:!overlap&&predicted===row.intent};
  });
  const eligible=results.filter(r=>!r.overlap);
  return {total:results.length,eligible:eligible.length,overlap:results.length-eligible.length,correct:eligible.filter(r=>r.correct).length,results};
 }
 return {validate,merge,evaluate,limits};
}

module.exports=makeDataset(canonical,tokenize,require('../../resources/chat/dialogues.json'));
