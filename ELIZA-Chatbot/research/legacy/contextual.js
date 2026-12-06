'use strict';

function makeContextual(canonical,config,composition,commands,network,model){
 const modes=['normal','romantico','flerte'];
 const validTopic=t=>typeof t==='string'&&Object.hasOwn(config,t);
 const effectiveMode=(mode,adult)=>modes.includes(mode)&&!(mode==='flerte'&&adult!==true)?mode:'normal';
 const requests=new Map(Object.entries(commands).flatMap(([act,phrases])=>phrases.map(p=>[canonical(p),act])));
 function capture(state,request){
  if(request.experimental!==true)return null;
  const act=requests.get(canonical(request.message));if(!act)return null;
  const mode=effectiveMode(request.mode,request.adult),ctx=state.context;
  if(!ctx||ctx.mode!==mode||!validTopic(ctx.topic)||!(ctx.ttl>=2))return null;
  const topic=ctx.topic,turns=[];
  for(const t of (state.history||[]).slice(-3).reverse()){
   if(t.mode!==mode||!(t.topic===topic||(!Object.hasOwn(t,'topic')&&t.intent===topic)))break;
   turns.push(t);
  }
  if(!turns.length)return null;
  const terms=composition.topics[topic]?.terms||[],dictionary=new Map(terms.map(t=>[canonical(t),t]));
  const term=config[topic].term?turns.map(t=>dictionary.get(canonical(t.message))).find(Boolean):null;
  const memory=config[topic].memory?(state.facts?.preferences||[]).slice().reverse().find(p=>p.likes===true&&typeof p.value==='string'&&dictionary.has(canonical(p.value)))?.value:null;
  const profile=['equilibrada','direta','brincalhona'].includes(request.profile)?request.profile:['equilibrada','direta','brincalhona'].includes(state.profile)?state.profile:'equilibrada';
  return {topic,mode,term,memory,profile,suggest:act==='suggest',lastQuestion:typeof turns[0].reply==='string'&&turns[0].reply.trim().endsWith('?'),depth:turns.length,recent:turns.map(t=>t.reply)};
 }
 function select(ctx){
  const data=config[ctx.topic];if(!data)return null;
  const candidates={question:data.questions,suggestion:data.suggestions};
  if(ctx.term&&data.term)candidates.term=[data.term.replace('{term}',()=>ctx.term)];
  if(ctx.memory&&data.memory)candidates.memory=[data.memory.replace('{term}',()=>ctx.memory)];
  const ranks=network.predict(model,ctx);
  const styled=text=>ctx.profile==='brincalhona'?'Bora explorar isso! '+text:text;
  // For an explicit suggestion, do not return an unrelated follow-up question.
  for(const {label} of ranks){
   if(ctx.suggest&&label==='question')continue;
   const pool=(candidates[label]||[]).map(styled).filter(t=>!ctx.recent.includes(t));
   if(pool.length)return {reply:pool[0],strategy:label};
  }
  return {reply:styled(data.suggestions[0]),strategy:'suggestion'};
 }
 function adapt(result,state,snapshot){
  if(!snapshot||!['continuidade','desconhecido'].includes(result.intent)||!['rule','fallback'].includes(result.method))return result;
  const selected=select(snapshot);if(!selected)return result;
  const next={...result,reply:selected.reply,intent:'continuidade',topic:snapshot.topic,mood:'curiosa',method:'neural-context',confidence:null,composed:true,strategy:selected.strategy};
  state.context.topic=snapshot.topic;state.context.ttl=3;state.context.mood='curiosa';
  const last=state.history?.at(-1);if(last)Object.assign(last,{reply:next.reply,intent:next.intent,topic:next.topic,method:next.method,composed:true,strategy:next.strategy});
  return next;
 }
 return {capture,select,adapt};
}

module.exports={makeContextual};
