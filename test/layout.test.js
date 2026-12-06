'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {ROOT,DATA,WEB,RESOURCES}=require('../src/paths');
const {copyRuntime}=require('../scripts/lib/runtime-fixture.cjs');
test('diretorios absolutos preservam a pasta privada na raiz',()=>{
 assert.equal(ROOT,path.resolve(__dirname,'..'));
 assert.equal(DATA,path.join(ROOT,'data'));
 assert.equal(WEB,path.join(ROOT,'web'));
 assert.equal(RESOURCES,path.join(ROOT,'resources'));
 for(const p of ['web/index.html','resources/chat/dialogues.json','resources/understanding/neural-model.json','studio/treinamento/trainer.py','studio/limpeza/cleaner.py','studio/tokenizacao/bpe.py','tools/corpus/corpus-cli.js'])assert.ok(fs.existsSync(path.join(ROOT,p)),p);
});
test('fixture do runtime não inclui dados privados nem treinamento',()=>{
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'eliza-layout-'));
 try{
  copyRuntime(ROOT,tmp);
  assert.ok(fs.existsSync(path.join(tmp,'src','server.js')));
  assert.ok(fs.existsSync(path.join(tmp,'web','index.html')));
  assert.ok(fs.existsSync(path.join(tmp,'resources','corpus','corpus-original.json')));
  assert.ok(fs.existsSync(path.join(tmp,'research','legacy','language.js')));
  assert.ok(!fs.existsSync(path.join(tmp,'data')));
  assert.ok(!fs.existsSync(path.join(tmp,'studio')));
  assert.ok(!fs.existsSync(path.join(tmp,'hybrid-output')));
 }finally{fs.rmSync(tmp,{recursive:true,force:true,maxRetries:5,retryDelay:200});}
});
