'use strict';

function makeGrammar(config,canonical){
 const articles={m:{s:["um","o"],p:["uns","os","dois"]},f:{s:["uma","a"],p:["umas","as","duas"]}};
 const verbMap=config.verbs.map(v=>({...v,key:canonical(v.input)})).sort((a,b)=>b.key.length-a.key.length);
 const nounForms=new Map();
 for(const n of config.nouns)for(const number of ["s","p"]){
  for(const article of articles[n.g][number]){
   const form=article+" "+n[number],base={text:form,topic:n.topic,actions:n.actions};
   nounForms.set(canonical(form),base);
   for(const a of config.adjectives){const text=form+" "+a[n.g+number];nounForms.set(canonical(text),{...base,text});}
  }
 }
 for(const n of config.proper)nounForms.set(canonical(n.term),{text:n.term,topic:n.topic,actions:n.actions});
 function parse(raw){
  if(typeof raw!=="string"||raw.includes("?")||/[,:;\/\\]/.test(raw))return null;
  const input=canonical(raw).replace(/^eu /,"");
  if(/\b(nao|nunca|nem|sem|mas|porem|talvez)\b/.test(input))return null;
  for(const verb of verbMap){
   if(!input.startsWith(verb.key+" "))continue;
   const noun=nounForms.get(input.slice(verb.key.length+1));
   if(!noun||!noun.actions.includes(verb.action))return null;
   return {verb:verb.output,action:verb.action,object:noun.text,topic:noun.topic};
  }
  return null;
 }
 function compose(raw,state,profile){
  const frame=parse(raw);if(!frame)return null;
  const prefix="Você "+frame.verb+" "+frame.object+".";
  const questions=config.questions[frame.action];
  const candidates=questions.map(q=>profile==="direta"?prefix+" "+q:profile==="brincalhona"?"Bora lá! "+prefix+" "+q:prefix+" "+q);
  const recent=(state.history||[]).slice(-5).map(t=>t.reply);
  const pool=candidates.filter(c=>!recent.includes(c));
  const choices=pool.length?pool:candidates.filter(c=>c!==recent.at(-1));
  const options=choices.length?choices:candidates;
  return {reply:options[Math.floor(Math.random()*options.length)],topic:frame.topic,frame};
 }
 return {parse,compose,forms:nounForms.size};
}

module.exports={makeGrammar};
