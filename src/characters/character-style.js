'use strict';
const {canonical}=require('../shared/text.js');

function makeStyle(canonical){
 const topics={musica:'música',filmes:'filmes',jogos:'jogos',tecnologia:'tecnologia',arte:'arte',comida:'culinária',livros:'livros',esporte:'esportes',animais:'animais',viagem:'viagens',trabalho:'trabalho',estudos:'estudos',clima:'clima',planos:'projetos'};
 const neutral=['saudacao','saudacao_retorno','agradecimento','despedida','humor','risada','brincadeira','adivinha','escolha_assunto','preferencia_assunto','criatividade','curiosidade_pessoal','aprendizado_habilidade',...Object.keys(topics)];
 const romantic=['afeto','romance','encontro','elogio_romantico','romance_cantada','romance_companhia'];
 const flirt=['flerte','provocacao','convite_flerte','flerte_desafio','flerte_humor'];
 const modes=['normal','romantico','flerte'];
 const options={normal:neutral,romantico:romantic,flerte:flirt};
 const defaults=()=>({interests:[],expression:'',humor:0,affection:0,flirt:0,repertoire:[]});
 const bad=msg=>{throw new RangeError(msg);};
 function clean(v,max,label,empty=false){if(typeof v!=='string'||v.length>max||/[\u0000-\u001f\u007f]/.test(v)||(!empty&&!v.trim()))bad(label+' inválido.');return v.trim();}
 function validate(value){
  if(value===undefined)return defaults();
  if(!value||typeof value!=='object'||Array.isArray(value))bad('Estilo inválido.');
  const out=defaults();
  for(const k of ['humor','affection','flirt']){const n=value[k]??0;if(!Number.isInteger(n)||n<0||n>2)bad('Intensidade inválida: '+k);out[k]=n;}
  out.expression=clean(value.expression??'',60,'Expressão',true);
  const interests=value.interests??[];
  if(!Array.isArray(interests)||interests.length>8||interests.some(t=>typeof t!=='string'||!Object.hasOwn(topics,t)))bad('Selecione até oito interesses válidos.');
  out.interests=[...new Set(interests)];
  const rows=value.repertoire??[];
  if(!Array.isArray(rows)||rows.length>20)bad('Limite de 20 respostas de repertório.');
  const seen=new Set();
  for(const row of rows){
   if(!row||typeof row!=='object'||!modes.includes(row.mode)||!options[row.mode].includes(row.intent))bad('Intenção ou modo inválido para repertório.');
   const reply=clean(row.reply,180,'Resposta'),key=row.mode+':'+row.intent+':'+canonical(reply);
   if(!canonical(reply))bad('Resposta sem texto.');
   if(!seen.has(key)){seen.add(key);out.repertoire.push({mode:row.mode,intent:row.intent,reply});}
  }
  return out;
 }
 function apply(card,result,request={}){
  if(!['pattern','association','neural','neural-dialogue-ranked'].includes(result.method))return result;
  const s=card.style||defaults(),mode=modes.includes(request.mode)&&!(request.mode==='flerte'&&request.adult!==true)?request.mode:'normal';
  const intent=result.intent,kind=neutral.includes(intent)?'normal':romantic.includes(intent)?'romantico':flirt.includes(intent)?'flerte':null;
  if(!kind||(kind!=='normal'&&kind!==mode))return result;
  // Do not replace composed references to explicitly registered personal preferences.
  const personalized=result.composed&&(card.state.facts?.preferences||[]).some(p=>typeof p.value==='string'&&canonical(p.value)&&(' '+canonical(result.reply)+' ').includes(' '+canonical(p.value)+' '));
  if(personalized)return result;
  const recent=(card.state.history||[]).slice(-5,-1).map(t=>t.reply);
  let reply=result.reply;
  const custom=s.repertoire.filter(r=>r.mode===kind&&r.intent===intent).map(r=>r.reply);
  if(custom.length){const fresh=custom.filter(r=>!recent.includes(r));reply=(fresh.length?fresh:custom)[0];}
  else if(intent==='escolha_assunto'&&s.interests.length){
   const choices=s.interests.map(t=>'Que tal conversarmos sobre '+topics[t]+'? É um dos assuntos do meu perfil.');
   reply=choices.find(r=>!recent.includes(r))||choices[0];
  }else if(kind==='normal'&&['saudacao','saudacao_retorno','brincadeira','humor','risada'].includes(intent)){
   const prefix=s.humor===2?'Modo bom humor ativado! ':s.humor===1?'Vamos nessa! ':'';
   reply=[s.expression,prefix.trim(),reply].filter(Boolean).join(' ');
  }else if(kind==='romantico'&&s.affection>0){
   reply=(s.affection===2?'Um abraço virtual bem carinhoso. ':'Com carinho: ')+reply;
  }else if(kind==='flerte'&&s.flirt>0){
   reply=(s.flirt===2?'Desafio de charme aceito! ':'Com um toque de charme: ')+reply;
  }
  if(reply===result.reply)return result;
  const next={...result,reply,method:'character-style',composed:false,confidence:null};
  const last=card.state.history?.at(-1);if(last)Object.assign(last,{reply,method:next.method,composed:false});
  return next;
 }
 return {validate,defaults,apply,topics,options};
}

module.exports=makeStyle(canonical);
