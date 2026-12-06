'use strict';

function makeConversation(canonical,config){
 const modes=['normal','romantico','flerte'];
 const validTopic=t=>typeof t==='string'&&Object.hasOwn(config,t);
 function events(state){if(!Array.isArray(state.events))state.events=[];return state.events;}
 function list(state,mode){return modes.includes(mode)?events(state).filter(e=>e.mode===mode):[];}
 function handle(raw,state,mode){
  const input=canonical(raw);
  if(!modes.includes(mode))return null;
  const remember=raw.match(/^(?:lembre(?:-se)?|registre|guarde)\s+que\s+(.{1,300}?)\s*[.!]?$/iu);
  if(remember&&!raw.includes('?')){
   const value=remember[1].trim(),key=canonical(value);
   if(!key)return null;
   const all=events(state),i=all.findIndex(e=>e.mode===mode&&e.key===key);
   if(i<0&&all.length>=100)return {intent:'episodio',reply:'A memória de acontecimentos está cheia (100 registros). Remova um registro antes de guardar outro.'};
   const item={key,value,mode,recordedAt:new Date().toISOString()};
   if(i>=0)all.splice(i,1);
   all.push(item);
   return {intent:'episodio',reply:'Registrei o que você pediu: “'+value+'”.'};
  }
  const remove=raw.match(/^esque(?:ça|ca|ce)\s+(?:o acontecimento|o registro)\s+(.{1,300}?)\s*[.!]?$/iu);
  if(remove){
   const all=events(state),i=all.findIndex(e=>e.mode===mode&&e.key===canonical(remove[1]));
   if(i<0)return {intent:'esquecer_episodio',reply:'Não encontrei esse acontecimento registrado neste modo.'};
   all.splice(i,1);
   return {intent:'esquecer_episodio',reply:'Removi o registro de acontecimentos. A mensagem original continua no histórico; Apagar memória remove ambos.'};
  }
  if(/^(o que pedi para lembrar|quais acontecimentos voce lembra|quais acontecimentos registrei|mostre meus acontecimentos|o que voce guardou)$/.test(input)){
   const rows=list(state,mode).slice(-5).reverse();
   return {intent:'memoria_episodica',reply:rows.length?'Você pediu que eu guardasse estes registros recentes:\n'+rows.map((e,i)=>(i+1)+'. '+e.value).join('\n'):'Ainda não há acontecimentos registrados neste modo.'};
  }
  if(/^(qual foi minha ultima mensagem|o que eu disse antes|o que eu acabei de dizer|qual foi a ultima coisa que eu disse)$/.test(input)){
   const last=(state.history||[]).at(-1);
   return {intent:'referencia',reply:last?.mode===mode&&typeof last.message==='string'?'Sua mensagem anterior foi: “'+last.message+'”.':'Não há uma mensagem imediatamente anterior neste modo.'};
  }
  if(/^(o que voce acabou de dizer|qual foi sua ultima resposta|repete sua ultima resposta|repita sua ultima resposta)$/.test(input)){
   const last=(state.history||[]).at(-1);
   return {intent:'referencia',reply:last?.mode===mode&&typeof last.reply==='string'?'Minha resposta anterior foi: “'+last.reply+'”.':'Não há uma resposta imediatamente anterior neste modo.'};
  }
  return null;
 }
 function followup(raw,ctx){
  if(!validTopic(ctx.topic))return null;
  const topic=config[ctx.topic],input=canonical(raw);
  if(raw.includes('?')||/\b(nao|nunca|nem|sem|mas|porem)\b/.test(input))return null;
  // Only reflect exact known topic terms; do not infer likes or facts from a fragment.
  const term=topic.terms.find(t=>canonical(t)===input);
  if(!term)return null;
  const past=Array.isArray(ctx.usedFollowups)?ctx.usedFollowups:[];
  const candidates=topic.questions.map(q=>q.replace('{term}',()=>term));
  const next=candidates.find(q=>!past.includes(q))||candidates.find(q=>q!==past.at(-1))||candidates[0];
  ctx.usedFollowups=[...past,next].slice(-8);
  return next;
 }
 return {handle,followup,list};
}

module.exports={makeConversation};
