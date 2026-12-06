'use strict';

function makeRhythm(){
 const casual=new Set(['saudacao','saudacao_retorno','bem','hobbies','humor','risada','brincadeira','adivinha','agradecimento','criatividade','curiosidade_pessoal','escolha_assunto','preferencia_assunto','musica','filmes','jogos','comida','tecnologia','arte','viagem','trabalho','estudos','clima','animais','livros','esporte','planos','continuidade','alegria','conquista']);
 const methods=new Set(['pattern','association','neural','neural-context','neural-dialogue-ranked','character-style']);
 const topicNames={musica:'música',filmes:'filmes',jogos:'jogos',comida:'culinária',tecnologia:'tecnologia',arte:'arte',viagem:'viagens',estudos:'estudos',animais:'animais',livros:'livros',esporte:'esportes',planos:'projetos'};
 const moodLabels={neutra:'Neutra',curiosa:'Curiosa',animada:'Animada',brincalhona:'Brincalhona',acolhedora:'Acolhedora',tranquila:'Tranquila'};
 function segments(turn,enabled=true){
  const reply=typeof turn?.reply==='string'?turn.reply:'';
  if(!enabled||!casual.has(turn.intent)||!methods.has(turn.method)||reply.length<45||reply.length>400||/[\r\n]/.test(reply))return [reply];
  // Split only at a sentence boundary followed by an uppercase letter.
  // Decimal numbers, abbreviations with short fragments, and line breaks stay intact.
  const boundaries=[...reply.matchAll(/[.!?] (?=[\p{Lu}])/gu)].map(m=>m.index+1);
  const eligible=boundaries.filter(i=>i>=18&&reply.length-i-1>=18&&!/\b(?:sr|sra|dr|dra|prof|etc|ex|vs|aprox|av|pág|fig)\.$/iu.test(reply.slice(0,i))&&!/\b\p{L}\.$/u.test(reply.slice(0,i)));
  if(!eligible.length)return [reply];
  const index=eligible.sort((a,b)=>Math.abs(a-reply.length/2)-Math.abs(b-reply.length/2))[0];
  const parts=[reply.slice(0,index),reply.slice(index+1)];
  return parts.join(' ')===reply?parts:[reply];
 }
 function delay(text,enabled=true,reducedMotion=false){return !enabled||reducedMotion?0:Math.min(550,Math.max(100,Math.round(String(text).length*3)));}
 function mood(value){return Object.hasOwn(moodLabels,value)?moodLabels[value]:moodLabels.neutra;}
 function suggestion(turn,card,session={}){
  if(!session.enabled||session.alreadyShown||!session.visible||session.busy||session.draft||session.dialog||session.mode!=='normal'||turn?.mode!=='normal'||!casual.has(turn?.intent)||!methods.has(turn?.method))return null;
  const topic=Object.hasOwn(topicNames,turn.topic)?turn.topic:null;
  if(topic)return 'Se quiser continuar, podemos explorar outro aspecto de '+topicNames[topic]+'.';
  const interest=(card?.style?.interests||[]).find(t=>Object.hasOwn(topicNames,t));
  return interest?'Sugestão de assunto: '+topicNames[interest]+'.':'Se quiser mudar de assunto, podemos conversar sobre livros, jogos ou arte.';
 }
 return {segments,delay,mood,suggestion};
}

if(typeof module==='object'&&module.exports)module.exports=makeRhythm();else globalThis.ElizaRhythm=makeRhythm();
