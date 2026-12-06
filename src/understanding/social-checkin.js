'use strict';
const {canonical}=require('../shared/text.js');

function makeSocial(canonical){
 const question=new Set(['tudo bem','tudo bom','esta tudo bem','esta tudo bom','tudo certo','beleza','de boa','suave']);
 const direct=new Set(['esta bem','voce esta bem','como esta','como voce esta','como voce vai','como vai','como voce esta hoje','como esta hoje','voce esta bem hoje','esta bem hoje','esta tudo bem com voce','tudo bem com voce','tudo bom com voce','como andam as coisas com voce','como estao as coisas','como voce se sente','como se sente','como voce ta','como ta','ta bem','vc ta bem','oi tudo bem','ola tudo bem','oi tudo bom','ola tudo bom','oi como vai','oi como voce esta','ola como voce esta','e ai tudo bem','e ai beleza','bom dia tudo bem','boa tarde tudo bem','boa noite tudo bem','e voce','e contigo','e com voce']);
 const reciprocal=new Set(['e voce','e contigo','e com voce']);
 const replies={
 equilibrada:['Tudo certo por aqui! E você, como está?','Tudo bem por aqui. Como você está hoje?','Por aqui está tudo funcionando bem. E com você?'],
 direta:['Tudo bem por aqui. E você?','Tudo certo! Como está seu dia?','Estou funcionando normalmente. E você?'],
 brincalhona:['Tudo certo por aqui! E você?','Tudo funcionando direitinho. E como vai você?','Meus circuitos estão em ordem! Como você está?']
 };
 const short=['Tudo certo por aqui!','Tudo bem por aqui.','Por aqui está tudo funcionando bem.'];
 function check(raw,state,mode,profile){
  const input=canonical(raw),last=state.history?.at(-1);
  const hasQuestion=String(raw).includes('?');
  if(!direct.has(input)&&!(hasQuestion&&question.has(input)))return null;
  if(reciprocal.has(input)&&(!last||last.mode!==mode||!['saudacao','estado_assistente','bem','tristeza','emocao','cansaco'].includes(last.intent)))return null;
  const recentlyAsked=last?.mode===mode&&typeof last.reply==='string'&&/\b(?:como (?:voce |esta |vai )|e voce|e com voce)\b/.test(canonical(last.reply))&&last.reply.includes('?');
  const options=recentlyAsked||reciprocal.has(input)?short:replies[profile]||replies.equilibrada;
  const recent=(state.history||[]).slice(-4).map(t=>t.reply);
  const fresh=options.filter(r=>!recent.includes(r));
  return {intent:'estado_assistente',reply:(fresh.length?fresh:options)[0],method:'social-checkin'};
 }
 return {check};
}

module.exports=makeSocial(canonical);
