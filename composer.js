'use strict';

function makeComposer(config,canonical){
 const allowedModes=['normal','romantico','flerte'];
 const validTopic=topic=>typeof topic==='string'&&Object.hasOwn(config.topics,topic);
 function memory(state){if(!state.topicMemory||typeof state.topicMemory!=='object'||Array.isArray(state.topicMemory))state.topicMemory={};return state.topicMemory;}
 function remember(state,topic,mode){
  if(!validTopic(topic)||!allowedModes.includes(mode))return;
  const ledger=memory(state);if(!ledger[mode]||typeof ledger[mode]!=='object'||Array.isArray(ledger[mode]))ledger[mode]={};
  const previous=ledger[mode][topic];ledger[mode][topic]={count:Math.min(100000,(Number.isSafeInteger(previous?.count)?previous.count:0)+1),lastAt:new Date().toISOString()};
 }
 function history(state,mode){const ledger=memory(state)[mode]||{};return Object.entries(ledger).filter(([topic,entry])=>validTopic(topic)&&Number.isSafeInteger(entry?.count)&&entry.count>0&&typeof entry.lastAt==='string').sort((a,b)=>b[1].lastAt.localeCompare(a[1].lastAt)||b[1].count-a[1].count).map(([topic,entry])=>({topic,label:config.topics[topic].label,count:entry.count,lastAt:entry.lastAt}));}
 function summary(state,mode){const records=history(state,mode);if(!records.length)return 'Ainda não registrei assuntos recorrentes neste modo.';return 'Neste modo, conversamos sobre '+records.slice(0,5).map(r=>r.label).join(', ')+'.';}
 function pick(candidates,past,rng=Math.random){const recent=past.slice(-5).map(t=>t.reply);const fresh=candidates.filter(s=>!recent.includes(s));const pool=fresh.length?fresh:candidates.filter(s=>s!==past.at(-1)?.reply);const options=pool.length?pool:candidates;return options[Math.floor(rng()*options.length)];}
 function preference(state,topic){const terms=new Set(config.topics[topic].terms.map(canonical));return (state.facts?.preferences||[]).slice().reverse().find(p=>p.likes===true&&typeof p.value==='string'&&terms.has(canonical(p.value)))?.value;}
 function compose(state,intent,topic,profile){
  if(!Object.hasOwn(config.styles,profile))profile='equilibrada';
  const past=state.history||[];
  if(intent==='saudacao'){
   const name=state.facts?.name;
   const address=typeof name==='string'&&name.trim()?', '+name.trim():'';
   const candidates=config.greetings[profile].flatMap(g=>config.greetingQuestions.map(q=>g.replace('{address}',()=>address)+' '+q));
   return pick(candidates,past);
  }
  if(!validTopic(topic)||intent!==topic)return null;
  const data=config.topics[topic],value=preference(state,topic);
  const questions=data.questions;
  const candidates=config.styles[profile].flatMap(prefix=>questions.map(q=>prefix+' '+q));
  if(value&&data.personal?.length){
   const personalized=data.personal.map(t=>t.replace('{preference}',()=>value));
   const recent=past.slice(-5).map(t=>t.reply);
   const fresh=personalized.filter(t=>!recent.includes(t));
   if(fresh.length)return pick(fresh,past);
  }
  return pick(candidates,past);
 }
 return {compose,remember,history,summary};
}

module.exports={makeComposer};
