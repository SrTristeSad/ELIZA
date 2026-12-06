const test=require('node:test');const assert=require('node:assert/strict');const {respond}=require('../engine');
test('saudação com acento',()=>assert.equal(respond('Olá!',{}).intent,'saudacao'));
test('memória de nome',()=>{const s={};respond('Me chamo Alex',s);assert.match(respond('qual meu nome?',s).reply,/Alex/);});
test('flerte exige modo e maioridade',()=>{assert.equal(respond('flerta comigo',{},'flerte',false).intent,'desconhecido');assert.equal(respond('flerta comigo',{},'flerte',true).intent,'flerte');});
test('não repete resposta imediatamente',()=>{const s={};assert.notEqual(respond('oi',s).reply,respond('oi',s).reply);});
test('limita histórico',()=>{const s={};for(let i=0;i<205;i++)respond('oi',s);assert.equal(s.history.length,200);});
