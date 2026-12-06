const test=require('node:test');
const assert=require('node:assert/strict');
const nn=require('../research/legacy/conditional-language.js');
const data=require('../resources/research/conditional-data.json');
const models=require('../resources/research/conditional-models.json');
const lab=nn.create(data,models);
const samples=data.map((g,i)=>lab.generate({prompt:g.evaluation,mode:g.mode,adult:true,temperature:.7},nn.seeded(81+i)));
test("treinamento reduz perda",()=>assert.ok((()=>Object.values(models).every(m=>m.training.after<m.training.before))()));
test("softmax soma um",()=>assert.ok((()=>Math.abs(nn.forward(models.normal,[0,1],[0,0]).p.reduce((a,b)=>a+b,0)-1)<1e-10)()));
test("rejeita mensagem desconhecida",()=>assert.ok((()=>lab.generate({prompt:"qual é a capital da noruega?"}).text===null)()));
test("rejeita negação",()=>assert.ok((()=>lab.generate({prompt:"não quero conversar sobre música"}).text===null)()));
test("flerte indisponível sem confirmação",()=>assert.ok((()=>lab.generate({prompt:"quero uma cantada nerd",mode:"flerte"}).text===null)()));
test("romance separado",()=>assert.ok((()=>lab.generate({prompt:"me diga algo fofo"}).text===null)()));
test("mensagem condiciona distribuição",()=>assert.ok((()=>{const m=models.normal;const i=m.input.indexOf("musica"),j=m.input.indexOf("jogos");const a=nn.forward(m,[i],[0,0]).p,b=nn.forward(m,[j],[0,0]).p;return a.some((v,k)=>Math.abs(v-b[k])>.001)})()));
test("geração com prompt",()=>assert.ok((()=>samples[0].text&&samples[0].method==="conditional-neural")()));
test("ranking responde ao assunto",()=>assert.ok((()=>data.every(g=>{const r=lab.rank({prompt:g.evaluation,mode:g.mode,adult:true},g.intent);return r&&g.answers.includes(r.text)}))()));
test("ranking rejeita intenção divergente",()=>assert.ok((()=>lab.rank({prompt:"vamos falar de música"},"jogos")===null)()));
test("chat experimental desativado por padrão",()=>assert.ok((()=>{const r={reply:"Original",intent:"musica",method:"pattern"};return lab.adapt(r,{history:[]},{message:"vamos falar de música"})===r})()));
test("chat mantém fato",()=>assert.ok((()=>{const r={reply:"Original",intent:"musica",method:"knowledge"};return lab.adapt(r,{history:[]},{message:"vamos falar de música",experimental:true})===r})()));
test("chat mantém resposta aprendida",()=>assert.ok((()=>{const r={reply:"Original",intent:"musica",method:"learned"};return lab.adapt(r,{history:[]},{message:"vamos falar de música",experimental:true})===r})()));
test("chat usa ranking e grava resposta correta",()=>assert.ok((()=>{const s={history:[{reply:"Original"}]},r=lab.adapt({reply:"Original",intent:"musica",method:"pattern"},s,{message:"vamos falar de música",experimental:true});return r.method==="neural-dialogue-ranked"&&s.history[0].reply===r.reply})()));
test("evita resposta recente",()=>assert.ok((()=>{const g=data[0],r=lab.rank({prompt:g.prompts[0]},g.intent,[g.answers[0]]);return r.text===g.answers[1]})()));
test("pesos serializáveis",()=>assert.ok((()=>nn.create(data,JSON.parse(JSON.stringify(models))).rank({prompt:"vamos falar de música"},"musica").text===lab.rank({prompt:"vamos falar de música"},"musica").text)()));

test('normaliza diga e fala em pedidos de carinho',()=>assert.ok(lab.match('me diga algo fofo','romantico')?.intent==='romance'));
test('rejeita palavra isolada ambigua',()=>assert.ok(lab.match('música')===null));

test('preserva composicao com preferencia',()=>{const r={reply:'Você comentou que gosta de jazz.',intent:'musica',method:'pattern',profile:'equilibrada',composed:true};assert.ok(lab.adapt(r,{facts:{preferences:[{value:'jazz',likes:true}]},history:[]},{message:'vamos falar de música',experimental:true})===r);});
test('preserva composicao com personalidade direta',()=>{const r={reply:'Certo. Qual artista?',intent:'musica',method:'pattern',profile:'direta',composed:true};assert.ok(lab.adapt(r,{history:[]},{message:'vamos falar de música',experimental:true})===r);});
