'use strict';
const dialogues = require('./dialogues.json');
const normalize = text => String(text).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9 ]/g,' ').replace(/\s+/g,' ').trim();
const modes = ['normal','romantico','flerte'];
function respond(message, state, mode='normal', adult=false) {
  const input=normalize(message);
  if (!input) throw new Error('Mensagem vazia');
  if (!modes.includes(mode) || (mode==='flerte' && adult!==true)) mode='normal';
  state.facts ||= {}; state.history ||= [];
  let reply, intent='desconhecido';
  const name=String(message).trim().match(/^(?:me chamo|meu nome é|meu nome e)\s+([\p{L}][\p{L} '\-]{0,59})[.!]?$/iu);
  if(name){ state.facts.name=name[1].trim(); reply='Prazer, '+state.facts.name+'!'; intent='nome'; }
  else if(/^(qual (e )?meu nome|lembra (do )?meu nome)$/.test(input)){reply=state.facts.name?'Você me disse que se chama '+state.facts.name+'.':'Ainda não sei seu nome.'; intent='memoria';}
  else {
    const matches=dialogues.filter(d=>!d.mode || d.mode===mode || (d.mode==='romantico' && mode==='flerte')).flatMap(d=>d.patterns.map(p=>({d,p:normalize(p)}))).filter(({p})=>input===p || (p.split(' ').length>=2 && (' '+input+' ').includes(' '+p+' '))).sort((a,b)=>Number(b.p===input)-Number(a.p===input)||b.p.length-a.p.length);
    if(matches.length){const d=matches[0].d; intent=d.intent; const last=state.history.at(-1)?.reply; const choices=d.replies.filter(r=>r!==last); reply=(choices.length?choices:d.replies)[Math.floor(Math.random()*(choices.length||d.replies.length))];}
    else {reply='Ainda não sei responder bem a isso. Pode explicar de outra maneira?';}
  }
  state.history.push({message,reply,intent,mode,time:new Date().toISOString()}); state.history=state.history.slice(-200);
  return {reply,intent};
}
module.exports={respond,normalize};
