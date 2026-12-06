'use strict';
const {canonical}=require('../shared/text.js');
const {topics}=require('../../resources/chat/composition.json');
const understanding=require('../understanding/understanding.js');

function makeMemory(canonical,topics,understanding){
 const modes=['normal','romantico','flerte'],limit=500;
 const archiveIntents=new Set(['musica','filmes','jogos','tecnologia','arte','comida','livros','esporte','animais','viagem','trabalho','estudos','clima','planos','continuidade']);
 const stop=new Set('a o as os um uma de do da dos das em no na nos nas com para por e que eu voce me meu minha sobre assunto foi falei falamos conversa conversamos lembro lembrar'.split(' '));
 const tokens=v=>[...new Set(canonical(v).split(' ').filter(w=>w.length>=2&&!stop.has(w)))];
 const fail=msg=>{throw new RangeError(msg);};
 function checkMode(mode,adult){if(!modes.includes(mode)||(mode==='flerte'&&adult!==true))fail('Modo inválido ou não autorizado.');}
 function rows(state){return Array.isArray(state.archive)?state.archive:[];}
 function events(state){return Array.isArray(state.events)?state.events:[];}
 function text(v,max,label){if(typeof v!=='string'||!v.trim()||v.length>max||!canonical(v))fail(label+' inválido.');return v.trim();}
 function saveTurn(state,turn,mode,adult){
  checkMode(mode,adult);
  if(!turn||typeof turn.id!=='string'||turn.mode!==mode||typeof turn.message!=='string'||typeof turn.reply!=='string')fail('Turno não encontrado neste modo.');
  if(['memoria_longa','retomar_assunto','memoria_episodica','referencia','memoria','memoria_tematica','esquecer','esquecer_episodio','episodio','nome','preferencia'].includes(turn.intent))fail('Este turno de memória não pode ser arquivado.');
  const all=rows(state),found=all.find(r=>r.id===turn.id);
  if(found)return {saved:true,existing:true};
  if(all.length>=limit)return {saved:false,reason:'Arquivo cheio. Remova uma lembrança antes de guardar outra.'};
  if(turn.message.length>2000||turn.reply.length>4000)return {saved:false,reason:'Turno acima do limite de armazenamento.'};
  state.archive=all;all.push({id:turn.id,mode,topic:Object.hasOwn(topics,turn.topic)?turn.topic:null,message:turn.message,reply:turn.reply,recordedAt:turn.time||new Date().toISOString(),pinned:false});
  return {saved:true,existing:false};
 }
 function autoSave(state,turn,request){
  if(request.archive!==true||!archiveIntents.has(turn?.intent)||!Object.hasOwn(topics,turn.topic)||turn.mode!=='normal'||!['pattern','association','neural','grammar','rule','neural-context','neural-dialogue-ranked','character-style'].includes(turn.method))return null;
  return saveTurn(state,turn,'normal',false);
 }
 function combined(state,mode){
  return [...rows(state).filter(r=>r.mode===mode).map(r=>({...r,type:'turn'})),...events(state).filter(r=>r.mode===mode).map(r=>({type:'event',id:r.key,mode:r.mode,message:r.value,reply:'',recordedAt:r.recordedAt,pinned:r.pinned===true,editedAt:r.editedAt}))];
 }
 function score(query,item){
  const q=tokens(query),content=new Set(tokens(item.message+' '+(item.topic?topics[item.topic]?.label||'':'')));
  if(!q.length)return 0;
  const n=q.filter(t=>content.has(t)).length;
  if(n/q.length<.6){
   const expanded=new Set(understanding.memoryTokens(item.message+' '+(item.topic?topics[item.topic]?.label||'':'')));
   const equivalent=q.filter(t=>expanded.has(understanding.memoryTokens(t)[0])).length;
   return equivalent&&equivalent/q.length>=.6?.45*(equivalent/q.length):0;
  }
  if(!n)return 0;
  const phrase=' '+canonical(item.message)+' ',needle=canonical(query);
  return n/q.length+(phrase.includes(' '+needle+' ')?1:0)+Math.min(n,8)*.01;
 }
 function list(state,{mode='normal',adult=false,query='',type='all',offset=0,limit:page=30,order='relevance'}={}){
  checkMode(mode,adult);
  if(typeof query!=='string'||query.length>200||!['all','event','turn'].includes(type)||!['relevance','recent','oldest'].includes(order)||!Number.isInteger(offset)||offset<0||offset>1000||!Number.isInteger(page)||page<1||page>50)fail('Filtro inválido.');
  const matches=combined(state,mode).filter(r=>type==='all'||r.type===type).map(r=>({...r,score:query.trim()?score(query,r):0})).filter(r=>!query.trim()||r.score>0);
  const date=(a,b)=>String(b.recordedAt||'').localeCompare(String(a.recordedAt||''));
  matches.sort((a,b)=>order==='oldest'?-date(a,b):order==='recent'?date(a,b):(b.score-a.score||Number(b.pinned)-Number(a.pinned)||date(a,b)));
  return {entries:matches.slice(offset,offset+page),total:matches.length,offset,limit:page,archiveCount:rows(state).length,archiveLimit:limit};
 }
 function locate(state,input){
  const {mode='normal',adult=false,type,id}=input;checkMode(mode,adult);
  if(!['event','turn'].includes(type)||typeof id!=='string')fail('Lembrança inválida.');
  const all=type==='event'?events(state):rows(state),index=all.findIndex(r=>r.mode===mode&&(type==='event'?r.key:r.id)===id);
  if(index<0)fail('Lembrança não encontrada neste modo.');
  return {all,index,row:all[index],mode,type};
 }
 function update(state,input){
  const {all,index,row,mode,type}=locate(state,input);
  if(typeof input.pinned!=='boolean')fail('Prioridade inválida.');
  const message=text(input.message,type==='event'?300:2000,'Texto');
  const editedAt=new Date().toISOString();
  if(type==='event'){
   const key=canonical(message);
   if(all.some((r,i)=>i!==index&&r.mode===mode&&r.key===key))fail('Já existe um acontecimento com esse texto.');
   all[index]={...row,key,value:message,pinned:input.pinned,editedAt};
  }else all[index]={...row,message,reply:text(input.reply,4000,'Resposta'),pinned:input.pinned,editedAt};
  return {updated:true};
 }
 function remove(state,input){const {all,index}=locate(state,input);all.splice(index,1);return {removed:true};}
 function handle(raw,state,mode){
  const input=canonical(raw);
  const search=input.match(/^(?:busque na memoria|procure na memoria|pesquise na memoria|o que lembra sobre) (.{1,200})$/);
  if(search){
   const found=list(state,{mode,adult:true,query:search[1],limit:3}).entries;
   return {intent:'memoria_longa',reply:found.length?'Encontrei estes registros neste modo:\n'+found.map(r=>'• '+(r.type==='event'?'Acontecimento: ':r.editedAt?'Trecho editado: ':'Você escreveu: ')+r.message).join('\n'):'Não encontrei uma lembrança arquivada sobre esse assunto neste modo.'};
  }
  const resume=input.match(/^retome (?:o assunto|a conversa sobre) (.{1,100})$/);
  if(resume){
   const topic=Object.keys(topics).find(t=>canonical(t)===resume[1]||canonical(topics[t].label)===resume[1]);
   if(!topic||!Object.hasOwn(state.topicMemory?.[mode]||{},topic))return {intent:'retomar_assunto',reply:'Não encontrei esse assunto registrado neste modo. Podemos começar uma conversa nova sobre ele.'};
   const last=rows(state).filter(r=>r.mode===mode&&r.topic===topic).sort((a,b)=>String(b.recordedAt).localeCompare(String(a.recordedAt)))[0];
   return {intent:'retomar_assunto',topic,reply:'Já conversamos sobre '+topics[topic].label+'.'+(last?' '+(last.editedAt?'Um trecho editado do arquivo diz: “':'Um trecho guardado diz: “')+last.message+'”.':'')+' Qual parte você quer retomar?'};
  }
  return null;
 }
 return {saveTurn,autoSave,list,update,remove,handle,score,limit};
}

module.exports=makeMemory(canonical,topics,understanding);
