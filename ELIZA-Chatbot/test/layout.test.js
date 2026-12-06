'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {ROOT,DATA,WEB,RESOURCES,resolveData}=require('../src/paths');
const {copyRuntime}=require('../scripts/lib/runtime-fixture.cjs');
test('diretorios absolutos preservam a pasta privada na raiz',()=>{
 assert.equal(ROOT,path.resolve(__dirname,'..'));
 assert.equal(DATA,resolveData(ROOT));
 assert.equal(WEB,path.join(ROOT,'web'));
 assert.equal(RESOURCES,path.join(ROOT,'resources'));
 for(const p of ['web/index.html','resources/chat/dialogues.json','resources/understanding/neural-model.json','tools/corpus/corpus-cli.js'])assert.ok(fs.existsSync(path.join(ROOT,p)),p);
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

test('dados legados permanecem disponíveis e conflito não escolhe memória silenciosamente',()=>{
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'eliza-migration-'));
 try{
  const app=path.join(tmp,'ELIZA-Chatbot'),studio=path.join(tmp,'ELIZA-Studio');
  fs.mkdirSync(path.join(app,'data'),{recursive:true});
  fs.mkdirSync(studio);fs.writeFileSync(path.join(studio,'README.md'),'Studio');
  fs.mkdirSync(path.join(tmp,'data'));fs.writeFileSync(path.join(tmp,'data','local.json'),'{}');
  assert.equal(resolveData(app),path.join(tmp,'data'));
  fs.writeFileSync(path.join(app,'data','local.json'),'{}');
  assert.throws(()=>resolveData(app),/pastas antiga e nova/);
  fs.rmSync(path.join(tmp,'data'),{recursive:true});
  assert.equal(resolveData(app),path.join(app,'data'));
 }finally{fs.rmSync(tmp,{recursive:true,force:true});}
});
