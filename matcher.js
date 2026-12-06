'use strict';

function makeMatcher(dialogues,lexicon,canonical){
 const aliases=new Map();
 for(const group of lexicon.groups){const root=canonical(group[0]);for(const word of group)aliases.set(canonical(word),root);}
 const stop=new Set(lexicon.stopWords);
 const tokens=text=>[...new Set(canonical(text).split(" ").filter(w=>w&&!stop.has(w)).map(w=>aliases.get(w)||w))];
 const indexed=dialogues.map(d=>({...d,prepared:d.patterns.map(p=>({text:canonical(p),tokens:tokens(p)}))}));
 const allowed=new Set(lexicon.fuzzyIntents);
 const negated=text=>/\b(nao|nunca|nem|sem)\b/.test(text);
 function match(input,mode){
  const permitted=indexed.filter(d=>!d.mode||d.mode===mode||(d.mode==="romantico"&&mode==="flerte"));
  let exact=null;
  for(const d of permitted){
   for(const p of d.prepared){
    if(negated(input)!==negated(p.text))continue;
    const identical=input===p.text,contained=p.text.includes(" ")&&(" "+input+" ").includes(" "+p.text+" ");
    if(!identical&&!contained)continue;
    const score=(identical?1000:0)+p.text.length+(d.intent==="limite"?2000:0);
    if(!exact||score>exact.score)exact={d,score};
   }
  }
  if(exact)return {dialogue:exact.d,method:"pattern",confidence:1};
  if(negated(input))return null;
  const query=tokens(input);
  if(query.length<2||query.length>12)return null;
  const set=new Set(query);
  const scored=[];
  for(const d of permitted){
   if(d.mode||!allowed.has(d.intent))continue;
   let score=0;
   for(const p of d.prepared){
    if(p.tokens.length<2||negated(p.text))continue;
    const common=p.tokens.filter(t=>set.has(t)).length;
    if(common<2)continue;
    const similarity=2*common/(query.length+p.tokens.length);
    if(common/p.tokens.length>=0.8&&similarity>=0.67)score=Math.max(score,similarity);
   }
   if(score)scored.push({d,score});
  }
  scored.sort((a,b)=>b.score-a.score);
  if(!scored.length||scored[0].score-(scored[1]?.score||0)<0.12)return null;
  return {dialogue:scored[0].d,method:"association",confidence:scored[0].score};
 }
 return {match};
}

module.exports={makeMatcher};
