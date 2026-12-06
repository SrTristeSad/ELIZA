const test=require('node:test');
const assert=require('node:assert/strict');
const {tokenize,detokenize,makeLanguage}=require('../research/legacy/language.js');
const corpus=require('../resources/research/language-corpus.json');
const lab=makeLanguage(corpus);
function seeded(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}
const examples=lab.available('flerte',true).map(({topic})=>lab.generate({topic,mode:'flerte',adult:true},seeded(42)));
test("tokeniza acentos e pontuação",()=>assert.ok((()=>JSON.stringify(tokenize("Olá, música!"))===JSON.stringify(["olá",",","música","!"]))()));
test("reconstrói pontuação",()=>assert.ok((()=>detokenize(["olá",",","música","!"])==="Olá, música!")()));
test("temas normais disponíveis",()=>assert.ok((()=>lab.available().length===3)()));
test("romance isolado",()=>assert.ok((()=>lab.available("romantico").length===4)()));
test("flerte exige maioridade",()=>assert.ok((()=>lab.available("flerte",false).length===3)()));
test("flerte habilitado",()=>assert.ok((()=>lab.available("flerte",true).length===5)()));
test("bloqueia geração em modo incorreto",()=>assert.ok((()=>{try{lab.generate({topic:"flerte"});return false}catch(e){return e instanceof RangeError}})()));
test("bloqueia romance no normal",()=>assert.ok((()=>{try{lab.generate({topic:"romance"});return false}catch(e){return e instanceof RangeError}})()));
test("rejeita temperatura inválida",()=>assert.ok((()=>{try{lab.generate({temperature:10});return false}catch(e){return e instanceof RangeError}})()));
test("rejeita tópico desconhecido",()=>assert.ok((()=>{try{lab.generate({topic:"constructor"});return false}catch(e){return e instanceof RangeError}})()));
test("geração reproduzível",()=>assert.ok((()=>lab.generate({},seeded(42)).text===lab.generate({},seeded(42)).text)()));
test("frase nova real",()=>assert.ok((()=>{const r=lab.generate({},seeded(42));return r.text&&r.novel&&!corpus.cotidiano.includes(r.text)})()));
test("frases terminam com pontuação",()=>assert.ok((()=>examples.every(r=>r.text&&/[.!?]$/.test(r.text)))()));
test("frases novas em cada tema",()=>assert.ok((()=>examples.every(r=>r.novel&&!corpus[r.topic].includes(r.text)))()));
test("geração limitada",()=>assert.ok((()=>examples.every(r=>r.wordCount<=40))()));
test("sem vazamento de temas restritos",()=>assert.ok((()=>{try{lab.generate({topic:"flerte",mode:"flerte",adult:false});return false}catch(e){return e instanceof RangeError}})()));
test("retorna falha quando não há novidade possível",()=>assert.ok((()=>{const single=Object.fromEntries(Object.entries(corpus).map(([k,v])=>[k,[v[0]]]));return makeLanguage(single).generate({},seeded(1)).text===null;})()));

test('filtro estrutural de frases',()=>assert.ok(examples.every(r=>r.wordCount>=6&&r.wordCount<=20&&tokenize(r.text).filter(w=>w==='pode'||w==='podem').length===1)));
