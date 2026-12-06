'use strict';
const dialogues = require('../../resources/chat/dialogues.json');
const {profiles,topics} = require('../../resources/chat/personality.json');
const {makeMatcher} = require('../understanding/matcher.js');
const lexicon = require('../../resources/understanding/lexicon.json');
const knowledge = require('../../resources/chat/knowledge.json');
const {makeLearning} = require('../memory/learning.js');
const {makeComposer} = require('./composer.js');
const composition = require('../../resources/chat/composition.json');
const {makeNeural}=require('../understanding/neural.js');
const neuralModel=require('../../resources/understanding/neural-model.json');
const {makeEmotion}=require('../understanding/emotion.js');
const emotionConfig=require('../../resources/understanding/emotion-config.json');
const emotionModel=require('../../resources/understanding/emotion-model.json');
const {makeConversation}=require('./conversation.js');
const conversationConfig=require('../../resources/chat/conversation.json');
const {makeGrammar}=require('./grammar.js');
const grammarConfig=require('../../resources/chat/grammar.json');

const {normalize,canonical}=require('../shared/text.js');
const longMemory=require('../memory/long-memory.js');
const understanding=require('../understanding/understanding.js');
const social=require('../understanding/social-checkin.js');

function choose(replies,history){const recent=history.slice(-4).map(t=>t.reply);const fresh=replies.filter(r=>!recent.includes(r));const pool=fresh.length?fresh:replies.filter(r=>r!==history.at(-1)?.reply);const options=pool.length?pool:replies;return options[Math.floor(Math.random()*options.length)];}

const learning=makeLearning(canonical);
const grammar=makeGrammar(grammarConfig,canonical);
const conversation=makeConversation(canonical,conversationConfig);
const composer=makeComposer(composition,canonical);
const matcher=makeMatcher(dialogues,lexicon,canonical);
const neural=makeNeural(canonical,lexicon).classifier(neuralModel);
const emotion=makeEmotion(canonical,emotionConfig,makeNeural(canonical,emotionConfig.lexicon),emotionModel);
const neuralTopics=new Map(dialogues.filter(d=>!d.mode&&lexicon.fuzzyIntents.includes(d.intent)).map(d=>[d.intent,d]));
const factsIndex=new Map(knowledge.flatMap(f=>f.patterns.map(p=>[canonical(p),f])));
function matchIntent(input,mode,raw){
 const rule=matcher.match(input,mode);if(rule)return rule;
 const prediction=neural.predict(raw);
 const dialogue=prediction&&neuralTopics.get(prediction.label);
 return dialogue?{dialogue,method:'neural',confidence:prediction.score}:null;
}

function respond(message,state,mode='normal',adult=false,profile,corpus){
 const input=canonical(message);
 if(!input)throw new Error('Mensagem vazia');
 if(!['normal','romantico','flerte'].includes(mode)||(mode==='flerte'&&adult!==true))mode='normal';
 state.facts ||= {}; state.history ||= []; state.context ||= {topic:null,ttl:0,mood:'neutra'};
 state.facts.preferences ||= [];
 if(!Array.isArray(state.facts.preferences))state.facts.preferences=[];
 if(typeof profile==='string'&&Object.hasOwn(profiles,profile))state.profile=profile;
 if(typeof state.profile!=='string'||!Object.hasOwn(profiles,state.profile))state.profile='equilibrada';
 const style=profiles[state.profile], ctx=state.context;
 if(ctx.mode!==mode){ctx.topic=null;ctx.ttl=0;ctx.usedFollowups=[];ctx.mode=mode;}
 ctx.ttl=Math.max(0,(ctx.ttl||0)-1);if(!ctx.ttl)ctx.topic=null;
 let reply,intent='desconhecido',composed=false,emotional=false,grammatical=false,linguistic=null,extra={};
 const raw=String(message).trim();
 const name=raw.match(/^(?:me chamo|meu nome é|meu nome e)\s+([\p{L}][\p{L} '\-]{0,59})[.!]?$/iu);
 const preference=!raw.includes('?')&&raw.match(/^(?:(eu)\s+)?(?:(não|nao)\s+)?(gosto de|adoro|prefiro)\s+(.{1,100}?)\s*[.!]?$/iu);
 const forget=raw.match(/^esque(?:ça|ca|ce)\s+(?:que eu gosto de\s+)?(.{1,100}?)\s*[.!]?$/iu);
 const matched=matchIntent(input,mode,raw);
 const d=matched?.dialogue;
 const fact=factsIndex.get(input);
 const expressed=emotion.detect(raw);
 const episodic=conversation.handle(raw,state,mode)||longMemory.handle(raw,state,mode);
 if(episodic){reply=episodic.reply;intent=episodic.intent;ctx.topic=episodic.topic||null;ctx.ttl=ctx.topic?3:0;ctx.usedFollowups=[];}
 else if(name){state.facts.name=name[1].trim();reply='Prazer, '+state.facts.name+'!';intent='nome';}
 else if(/^(qual (e )?meu nome|lembra (do )?meu nome)$/.test(input)){reply=state.facts.name?'Você me disse que se chama '+state.facts.name+'.':'Ainda não sei seu nome.';intent='memoria';}
 else if(/^(o que (eu )?gosto|do que (eu )?gosto|quais (sao )?minhas preferencias|voce lembra do que eu gosto|o que voce sabe sobre mim)$/.test(input)){
  const likes=state.facts.preferences.filter(p=>p.likes).map(p=>p.value);
  const dislikes=state.facts.preferences.filter(p=>!p.likes).map(p=>p.value);
  const parts=[];if(state.facts.name&&input==='o que voce sabe sobre mim')parts.push('Seu nome é '+state.facts.name+'.');
  if(likes.length)parts.push('Você me contou que gosta de '+likes.join(', ')+'.');
  if(dislikes.length)parts.push('Você me contou que não gosta de '+dislikes.join(', ')+'.');
  reply=parts.join(' ')||'Ainda não tenho preferências registradas.';intent='memoria';
 }
 else if(forget){
  const key=canonical(forget[1]);const before=state.facts.preferences.length;
  state.facts.preferences=state.facts.preferences.filter(p=>canonical(p.value)!==key);
  reply=before===state.facts.preferences.length?'Não encontrei essa preferência na memória.':'Removi essa preferência da memória.';intent='esquecer';
 }
 else if(/^(quais assuntos ja conversamos|sobre o que ja conversamos|quais assuntos conversamos|quais nossos assuntos|lembra dos nossos assuntos)$/.test(input)){reply=composer.summary(state,mode);intent='memoria_tematica';ctx.topic=null;ctx.ttl=0;}
 else if(d?.intent==='limite'){reply=choose(d.replies,state.history);intent=d.intent;ctx.topic=null;ctx.ttl=0;}
 else if(preference&&!/^(voce|de voce|ti|de ti|eliza|da eliza|flerte)$/.test(canonical(preference[4]))){
  const value=preference[4].trim(), key=canonical(value);
  if(key){
   state.facts.preferences=state.facts.preferences.filter(p=>canonical(p.value)!==key);
   state.facts.preferences.push({value,likes:!preference[2]});
   state.facts.preferences=state.facts.preferences.slice(-50);
   reply=preference[2]?'Anotei que você não gosta de '+value+'.':'Anotei que você gosta de '+value+'. O que mais te chama a atenção nisso?';
   intent='preferencia';ctx.topic=null;ctx.ttl=0;
  }
 }
 if(!reply){
  const learned=learning.lookup(state,input,mode);
  if(learned){reply=learned.reply;intent='aprendido';ctx.topic=null;ctx.ttl=0;}
 }
 if(!reply&&fact){reply=fact.answer;intent='conhecimento';ctx.topic=null;ctx.ttl=0;}
 if(!reply){const check=social.check(raw,state,mode,state.profile);if(check){reply=check.reply;intent=check.intent;linguistic=check.method;ctx.topic=null;ctx.ttl=0;ctx.usedFollowups=[];}}
 if(!reply){
  const multi=understanding.multiple(raw,mode);
  if(multi){reply=multi.reply;intent='multi_assunto';linguistic='multi-topic';extra={topics:multi.topics};ctx.topic=null;ctx.ttl=0;}
 }
 if(!reply&&(!d||matched.method!=='pattern')){
  const correction=understanding.correction(raw,mode);
  if(correction){const item=correction.dialogue;intent=item.intent;reply=choose(item.styles?.[state.profile]||item.replies,state.history);linguistic=correction.method;extra={corrections:correction.changes};if(item.topic){composer.remember(state,item.topic,mode);ctx.topic=item.topic;ctx.ttl=3;}else{ctx.topic=null;ctx.ttl=0;}ctx.usedFollowups=[];}
 }
 if(!reply&&(!d||(!d.mode&&d.intent!=='limite'&&d.intent!=='pausa_conversa'))){
  const generated=grammar.compose(raw,state,state.profile);
  if(generated&&(!d||d.topic===generated.topic||d.intent==='planos')){reply=generated.reply;intent=generated.topic;composed=true;grammatical=true;composer.remember(state,generated.topic,mode);if(ctx.topic!==generated.topic)ctx.usedFollowups=[];ctx.topic=generated.topic;ctx.ttl=3;}
 }
 if(!reply&&d){
  intent=d.intent;
  reply=choose(d.styles?.[state.profile]||d.replies,state.history);
  if(!d.mode){const generated=composer.compose(state,intent,d.topic,state.profile);if(generated){reply=generated;composed=true;}}
  if(d.topic)composer.remember(state,d.topic,mode);
  if(d.clearTopic){ctx.topic=null;ctx.ttl=0;}
  else if(d.topic){if(ctx.topic!==d.topic)ctx.usedFollowups=[];ctx.topic=d.topic;ctx.ttl=3;}
  else if(!['saudacao','agradecimento'].includes(intent)){ctx.topic=null;ctx.ttl=0;}
 }
 if(!reply&&expressed){reply=choose(emotionConfig.responses[expressed.label],state.history);intent='emocao';emotional=true;ctx.topic=null;ctx.ttl=0;}
 if(!reply&&ctx.topic){const ref=understanding.reference(raw,ctx,mode);if(ref){reply=ref.reply;intent='continuidade';linguistic='context-reference';ctx.ttl=3;}}
 if(!reply&&ctx.topic){const followup=conversation.followup(raw,ctx);if(followup){reply=followup;intent='continuidade';}}
 if(!reply&&ctx.topic&&Object.hasOwn(topics,ctx.topic)&&/^(me conta mais|conte mais|fala mais|e depois|continua falando|vamos continuar)$/.test(input)){reply=choose(topics[ctx.topic],state.history);intent='continuidade';}
 if(!reply&&corpus){
  const hit=corpus.find(raw,mode,adult,state.history.slice(-5).map(t=>t.reply));
  if(hit){reply=hit.reply;intent='corpus_dialogo';linguistic=hit.method;extra={source:hit.source,corpusId:hit.id};ctx.topic=null;ctx.ttl=0;ctx.usedFollowups=[];}
 }
 // Unrecognized short utterances must not be interpreted as consent to continue an unrelated topic.
 if(!reply){reply=choose(style.fallback,state.history);ctx.topic=null;ctx.ttl=0;}
 ctx.mood=emotional?emotionConfig.tone[expressed.label]:['tristeza','ansiedade','raiva'].includes(intent)?'acolhedora':['humor','flerte','provocacao'].includes(intent)?'brincalhona':['continuidade','preferencia'].includes(intent)?'curiosa':'neutra';
 state.history.push({message,reply,intent,mode,topic:ctx.topic,composed,method:linguistic|| (grammatical?'grammar':emotional?'emotion':intent===d?.intent?matched.method:null),...extra,time:new Date().toISOString()});state.history=state.history.slice(-200);
 return {reply,intent,mood:ctx.mood,topic:ctx.topic,profile:state.profile,composed,method:linguistic|| (grammatical?'grammar':emotional?'emotion':intent==='aprendido'?'learned':intent==='conhecimento'?'knowledge':intent===d?.intent?matched.method:intent==='desconhecido'?'fallback':'rule'),...extra,confidence:linguistic?null:grammatical?null:emotional?expressed.score:intent===d?.intent?matched.confidence:null};
}

module.exports={respond,normalize,learning,composer,emotion,conversation,grammar};
