'use strict';

function makeEmotion(canonical,config,neural,model){
 const classifier=neural.classifier(model,{threshold:0.80,margin:0.35,minCoverage:0.5});
 const byCue=new Map(Object.entries(config.cues).flatMap(([label,words])=>words.map(w=>[canonical(w),label])));
 function detect(raw){
  const input=canonical(raw);
  // Limit inference to explicit first-person descriptions beginning with a feeling word.
  const m=input.match(/^(?:eu )?(?:estou|me sinto|sinto|estou me sentindo) (?:muito |muita |bem |um pouco |realmente |com )?([a-z]+)\b/);
  if(!m||String(raw).includes('?')||/\b(nao|nunca|nem|sem|mas|porem|embora|talvez)\b/.test(input))return null;
  const label=byCue.get(m[1]);if(!label)return null;
  const other=new Set(input.split(' ').map(w=>byCue.get(w)).filter(Boolean));
  if(other.size!==1)return null;
  const result=classifier.predict(raw);
  if(!result||result.label!==label)return null;
  return {label,score:result.score};
 }
 return {detect};
}

module.exports={makeEmotion};
