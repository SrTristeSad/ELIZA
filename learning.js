'use strict';

function makeLearning(canonical){
 const modes=['normal','romantico','flerte'];
 function checkMode(mode,adult){if(!modes.includes(mode)||(mode==='flerte'&&adult!==true))throw new RangeError('Modo inválido ou não autorizado.');}
 function entries(state){if(!Array.isArray(state.learned))state.learned=[];return state.learned;}
 function teach(state,{message,reply,mode='normal',adult=false}){
  checkMode(mode,adult);
  if(typeof message!=='string'||message.trim().length>500||!canonical(message)||typeof reply!=='string'||!reply.trim()||reply.trim().length>1000)throw new RangeError('Informe uma frase (até 500 caracteres) e uma resposta (até 1000 caracteres).');
  const key=canonical(message), all=entries(state), index=all.findIndex(e=>e.key===key&&e.mode===mode);
  if(index<0&&all.length>=500)throw new RangeError('Limite de 500 respostas ensinadas. Remova uma antes de adicionar outra.');
  const entry={key,message:message.trim(),reply:reply.trim(),mode,updatedAt:new Date().toISOString()};
  if(index>=0)all[index]=entry;else all.push(entry);
  return entry;
 }
 function lookup(state,input,mode){return entries(state).find(e=>e.key===input&&e.mode===mode);}
 function list(state,mode='normal',adult=false){checkMode(mode,adult);return entries(state).filter(e=>e.mode===mode);}
 function remove(state,{message,mode='normal',adult=false}){
  checkMode(mode,adult);
  if(typeof message!=='string'||!canonical(message))throw new RangeError('Frase inválida.');
  const all=entries(state),key=canonical(message),i=all.findIndex(e=>e.key===key&&e.mode===mode);
  if(i<0)return false;all.splice(i,1);return true;
 }
 return {teach,lookup,list,remove};
}

module.exports={makeLearning};
