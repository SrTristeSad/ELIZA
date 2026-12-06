'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const api=require('../../src/chat/corpus.js'),{canonical}=require('../../src/shared/text.js');
const permitted=new Set('saudacao bem rotina hobbies agradecimento despedida alegria tedio trabalho estudos musica filmes jogos comida tecnologia arte viagem amizade elogio critica desculpa assunto clima animais livros esporte planos sonhos conquista erro decisao risada manha noite pausa escolha_assunto discordancia preferencia_assunto segunda_opiniao criatividade curiosidade_pessoal objetivo aprendizado_habilidade brincadeira saudacao_retorno explicacao encorajamento'.split(' '));
const base=api.validate(require('../../resources/corpus/corpus-original.json')).filter(r=>r.mode==='normal'&&r.category!=='conhecimento');
// Each existing rule pattern gets ONE associated response, not a Cartesian product.
// These are derived authored examples, not additional human conversations.
const derived=require('../../resources/chat/dialogues.json').filter(d=>!d.mode&&permitted.has(d.intent)).flatMap(d=>d.patterns.filter(p=>!['tudo bem','oi tudo bem','ola tudo bem','bom dia tudo bem','como vai','oi como vai','oi como voce esta','ola como voce esta','e ai beleza'].includes(canonical(p))).map((prompt,i)=>({
 id:'rule-'+d.intent+'-'+i,source:'eliza-original-4',group:'rule-'+d.intent+'-'+i,mode:'normal',category:d.intent,prompt,reply:d.replies[i%d.replies.length],reviewed:true
})));
const extra=[
 ['Tudo bem?','Tudo certo por aqui! E você?'],['Você está bem?','Por aqui tudo funciona direitinho. Como vai você?'],['Como você está hoje?','Tudo bem por aqui. E como foi seu dia?'],
 ['E aí, tudo certo?','Tudo certo! O que tem de novo?'],['Tá tudo bem com você?','Sim, tudo funcionando por aqui. E você?'],['Como vai você?','Tudo tranquilo por aqui! Como estão as coisas aí?'],
 ['Oi, como você está?','Olá! Tudo bem por aqui. E você?'],['Opa, beleza?','Tudo certo! Como está o seu dia?'],['Tudo tranquilo?','Tudo tranquilo por aqui. E contigo?'],
 ['Estou bem, obrigado por perguntar.','Que bom saber!'],['Tô bem hoje.','Que bom! Como foi seu dia?'],['Meu dia foi bom.','Legal! O que aconteceu de interessante?'],
 ['Quero conversar um pouco.','Claro. O que está passando pela sua cabeça?'],['Tenho uma coisa para contar.','Pode contar. Estou acompanhando.'],['Hoje não tenho nenhum assunto em mente.','Podemos começar com algo simples: como foi seu dia?'],
 ['Acabei de tomar café.','Foi um café rápido ou você conseguiu aproveitar um pouco?'],['Estou pensando no almoço.','Já sabe o que vai comer?'],['Vou fazer comida agora.','O que você vai preparar?'],
 ['Estou montando um jogo.','Que tipo de jogo você está criando?'],['Comecei a programar um aplicativo.','Qual é a ideia principal dele?'],['Quero aprender a desenhar.','Você já sabe qual estilo quer experimentar?'],
 ['Ouvi uma música ótima hoje.','Qual foi a música?'],['Estou escolhendo um filme para assistir.','Está com vontade de ver que tipo de filme?'],['Terminei de ler um livro.','O que achou do final?'],
 ['Hoje acordei cedo demais.','Deu para descansar um pouco ou o dia já começou corrido?'],['Finalmente chegou o fim de semana.','Tem algum plano ou vai descansar?'],['Vou dar uma volta para espairecer.','Uma caminhada pode mudar um pouco o ritmo do dia.'],
 ['Acho que vou ouvir música.','Já escolheu o que vai ouvir?'],['Estou com vontade de jogar alguma coisa.','Que tipo de jogo combina com seu humor hoje?'],['Tive uma ideia para uma história.','Conta um pouco da ideia.'],
 ['Terminei uma tarefa difícil.','Que bom! Qual foi a parte mais complicada?'],['Aprendi uma coisa nova hoje.','O que você aprendeu?'],['Tenho uma boa notícia.','Conta! O que aconteceu?'],
 ['Pode mudar de assunto?','Claro. Quer falar de música, jogos ou alguma outra coisa?'],['Não entendi sua resposta.','Posso explicar de outra maneira. Qual parte ficou confusa?'],['Isso foi engraçado.','Ainda bem que a piada funcionou!']
].map(([prompt,reply],i)=>({id:'social-v2-'+i,source:'eliza-original-4',group:'social-v2-'+i,mode:'normal',category:'social',prompt,reply,reviewed:true}));
const rows=api.validate([...base,...derived,...extra]);
// Prevent exact-prompt, exact-reply and source-group leakage, including derived patterns.
const roots=rows.map((_,i)=>i),seen=new Map();
const root=i=>{while(roots[i]!==i){roots[i]=roots[roots[i]];i=roots[i];}return i;};
rows.forEach((r,i)=>{for(const k of ['g:'+r.source+':'+r.group,'p:'+canonical(r.prompt),'r:'+canonical(r.reply)]){if(seen.has(k))roots[root(i)]=root(seen.get(k));else seen.set(k,i);}});
const groups=new Map();
rows.forEach((r,i)=>{const k=root(i);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(r);});
const split={train:[],validation:[],test:[]};
const ordered=[...groups.values()].sort((a,b)=>b.length-a.length||a[0].id.localeCompare(b[0].id,'en'));
const targets={train:rows.length*.8,validation:rows.length*.1,test:rows.length*.1};
for(const group of ordered){const dest=Object.keys(split).sort((a,b)=>(targets[b]-split[b].length)-(targets[a]-split[a].length))[0];split[dest].push(...group);}
if(Object.values(split).some(s=>!s.length))throw Error('Conjuntos vazios.');
for(const field of ['prompt','reply']){const owners=new Map();for(const [name,items] of Object.entries(split))for(const r of items){const k=canonical(r[field]);if(owners.has(k)&&owners.get(k)!==name)throw Error('Vazamento: '+field);owners.set(k,name);}}
const file=process.argv[2];if(!file)throw Error('Informe arquivo de saída.');
fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file,JSON.stringify(split),{flag:'wx'});
console.log(JSON.stringify({original:base.length,derived:derived.length,newAuthored:extra.length,unique:rows.length,groups:groups.size,splits:Object.fromEntries(Object.entries(split).map(([k,v])=>[k,v.length]))}));
