'use strict';
const {canonical}=require('../shared/text.js');

function makeUnderstanding(canonical,config,dialogues){
 const topics=config.topics,protectedWords=/\b(nao|nunca|nem|sem|pare|chega|esqueca|lembre|registre|guarde|meu nome|minhas preferencias)\b/;
 const dict=new Map(Object.entries(config.words).map(([k,v])=>[canonical(k),canonical(v)])),informal=new Map(Object.entries(config.informal).map(([k,v])=>[canonical(k),canonical(v)]));
 const patterns=new Map(dialogues.filter(d=>!d.mode&&Object.hasOwn(topics,d.intent)&&d.topic===d.intent).flatMap(d=>d.patterns.map(p=>[canonical(p),d])));
 const social=new Map(dialogues.filter(d=>!d.mode&&['saudacao','agradecimento','despedida','bem','preferencia_assunto'].includes(d.intent)).flatMap(d=>d.patterns.map(p=>[canonical(p),d])));
 const topicIndex=new Map(Object.entries(config.topicWords).flatMap(([t,words])=>words.map(w=>[canonical(w),t])));
 function corrected(raw){const input=canonical(raw);if(protectedWords.test(input))return {text:input,changes:[]};const changes=[];if(informal.has(input))return {text:informal.get(input),changes:[{from:input,to:informal.get(input)}]};const result=input.split(' ').map(w=>{const to=dict.get(w);if(to&&to!==w){changes.push({from:w,to});return to;}return w;}).join(' ');return {text:result,changes};}
 function correction(raw,mode){if(mode!=='normal'||String(raw).includes('?'))return null;const c=corrected(raw);if(!c.changes.length)return null;const d=patterns.get(c.text)||social.get(c.text);return d?{dialogue:d,changes:c.changes,method:'language-correction'}:null;}
 function multiple(raw,mode){if(mode!=='normal'||String(raw).includes('?')||protectedWords.test(canonical(raw)))return null;const m=corrected(raw).text.match(/^(?:vamos|quero|gostaria de) (?:falar|conversar) (?:de|sobre) (.+)$/);if(!m)return null;const parts=m[1].split(/\s+e\s+/);if(parts.length<2||parts.length>3)return null;const ids=parts.map(p=>topicIndex.get(p.trim()));if(ids.some(t=>!t)||new Set(ids).size!==ids.length)return null;return {topics:ids,reply:'Podemos conversar sobre '+ids.map(t=>topics[t]).join(' e ')+'. Por qual desses assuntos você prefere começar?'};}
 function reference(raw,ctx,mode){if(!ctx||ctx.mode!==mode||!ctx.ttl||!Object.hasOwn(topics,ctx.topic)||!config.references.includes(canonical(raw)))return null;return {topic:ctx.topic,reply:'Estamos falando de '+topics[ctx.topic]+'. Qual parte desse assunto você quer explorar melhor?'};}
 function memoryTokens(text){return canonical(text).split(' ').filter(Boolean).map(w=>topicIndex.has(w)?'tema:'+topicIndex.get(w):w);}
 return {corrected,correction,multiple,reference,memoryTokens};
}

module.exports=makeUnderstanding(canonical,require('../../resources/understanding/understanding.json'),require('../../resources/chat/dialogues.json'));
