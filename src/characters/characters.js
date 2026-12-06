'use strict';
const {randomUUID}=require('node:crypto');
const style=require('./character-style.js');
const appearance=require('./character-appearance.js');

function makeCharacters(makeId){
 const profiles=['equilibrada','direta','brincalhona'],limit=20;
 const fresh=profile=>({facts:{},history:[],profile});
 const defaultCard={id:'eliza',name:'ELIZA',description:'Assistente conversacional local.',greeting:'Oi! Sobre o que vamos conversar?',profile:'equilibrada'};
 function migrate(data){
  if(data?.version===2){
   if(!Array.isArray(data.characters)||!data.characters.some(c=>c.id==='eliza'))throw Error('Arquivo de personagens inválido.');
   return data;
  }
  if(!data||typeof data!=='object'||Array.isArray(data)||Object.hasOwn(data,'version'))throw Error('Memória incompatível.');
  const profile=profiles.includes(data.profile)?data.profile:'equilibrada';
  return {version:2,characters:[{...defaultCard,profile,state:data}]};
 }
 function get(db,id='eliza'){
  if(typeof id!=='string')throw new RangeError('Personagem inválido.');
  const c=db.characters.find(c=>c.id===id);if(!c)throw new RangeError('Personagem não encontrado.');return c;
 }
 function publicCard(c){const {state,...card}=c;return {...card,style:card.style||style.defaults(),appearance:card.appearance||appearance.defaults(),profile:profiles.includes(state.profile)?state.profile:card.profile};}
 function list(db){return db.characters.map(publicCard);}
 function clean(value,max,label,required=true){
  if(typeof value!=='string'||value.length>max||/[\u0000-\u001f\u007f]/.test(value)||(required&&!value.trim()))throw new RangeError(label+' inválido.');
  return value.trim();
 }
 function validate(input){
  if(!profiles.includes(input.profile))throw new RangeError('Personalidade inválida.');
  return {name:clean(input.name,40,'Nome'),description:clean(input.description??'',200,'Descrição',false),greeting:clean(input.greeting,240,'Saudação'),profile:input.profile,style:style.validate(input.style),appearance:appearance.validate(input.appearance)};
 }
 function create(db,input){
  if(db.characters.length>=limit)throw new RangeError('Limite de 20 personagens.');
  const card=validate(input),id=makeId();
  if(db.characters.some(c=>c.id===id))throw Error('Identificador duplicado.');
  const c={id,...card,state:fresh(card.profile)};db.characters.push(c);return publicCard(c);
 }
 function update(db,id,input){
  const c=get(db,id),card=validate({...input,style:input.style===undefined?c.style:input.style,appearance:input.appearance===undefined?c.appearance:input.appearance});
  if(id==='eliza'&&card.name!=='ELIZA')throw new RangeError('O nome da ELIZA original é fixo.');
  Object.assign(c,card);c.state.profile=card.profile;return publicCard(c);
 }
 function exportCard(db,id){
  const card=publicCard(get(db,id));
  const {name,description,greeting,profile,style,appearance}=card;
  return {format:'eliza-character',version:1,character:{name,description,greeting,profile,style,appearance}};
 }
 function importCard(db,file){
  if(!file||file.format!=='eliza-character'||file.version!==1||!file.character||typeof file.character!=='object'||Array.isArray(file.character))throw new RangeError('Ficha incompatível.');
  return create(db,file.character);
 }
 function remove(db,id){
  get(db,id);if(id==='eliza')throw new RangeError('A personagem original não pode ser excluída.');
  db.characters=db.characters.filter(c=>c.id!==id);return true;
 }
 function reset(db,id){const c=get(db,id);c.state=fresh(publicCard(c).profile);}
 function adapt(card,result){
  if(card.id==='eliza'||result.intent!=='identidade'||!['pattern','association','neural'].includes(result.method))return result;
  const next={...result,reply:'Sou '+card.name+', uma personagem conversacional simulada pela ELIZA.'+(card.description?' '+card.description:''),composed:false,method:'character'};
  const last=card.state.history.at(-1);if(last)Object.assign(last,{reply:next.reply,method:next.method,composed:false});
  return next;
 }
 return {migrate,get,list,create,update,remove,reset,adapt,publicCard,exportCard,importCard};
}

module.exports={makeCharacters,characters:makeCharacters(randomUUID)};
