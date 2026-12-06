'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const os=require('node:os');
const net=require('node:net');
const {spawn}=require('node:child_process');
const {setTimeout:wait}=require('node:timers/promises');

async function freePort(){
 const socket=net.createServer();
 await new Promise((resolve,reject)=>{socket.once('error',reject);socket.listen(0,'127.0.0.1',resolve);});
 const port=socket.address().port;
 await new Promise((resolve,reject)=>socket.close(e=>e?reject(e):resolve()));
 return port;
}
async function stop(child){
 if(!child||child.exitCode!==null||child.signalCode!==null)return;
 const exited=new Promise(resolve=>child.once('exit',resolve));
 child.kill();
 await Promise.race([exited,wait(2000)]);
 if(child.exitCode===null&&child.signalCode===null){child.kill('SIGKILL');await exited;}
}
test('servidor real: paginas, chat, memoria, isolamento e persistencia', {timeout:45000},async()=>{
 const root=path.resolve(__dirname,'..'),tmp=fs.mkdtempSync(path.join(os.tmpdir(),'eliza-smoke-'));
 let child,logs='';
 try{
  // Copy only shipped runtime files. Never copy or modify the user's data directory.
  for(const entry of fs.readdirSync(root,{withFileTypes:true})){
   if(entry.isFile()&&/\.(js|json|html)$/.test(entry.name))fs.copyFileSync(path.join(root,entry.name),path.join(tmp,entry.name));
  }
  const port=await freePort(),base='http://127.0.0.1:'+port;
  async function boot(){
   logs='';child=spawn(process.execPath,['server.js'],{cwd:tmp,env:{...process.env,PORT:String(port)},stdio:['ignore','pipe','pipe']});
   child.on('error',e=>{logs+=String(e);});child.stdout.on('data',d=>{logs+=d;});child.stderr.on('data',d=>{logs+=d;});
   for(let i=0;i<80;i++){
    if(child.exitCode!==null||child.signalCode!==null)throw Error('Servidor encerrou: '+logs);
    try{const r=await fetch(base+'/api/characters',{signal:AbortSignal.timeout(700)});if(r.ok){await r.arrayBuffer();return;}}catch{}
    await wait(100);
   }
   throw Error('Servidor nao iniciou: '+logs);
  }
  async function call(route,data,expected=200,origin=base){
   const r=await fetch(base+route,{...(data===undefined?{}:{method:'POST',headers:{'content-type':'application/json',origin},body:JSON.stringify(data)}),signal:AbortSignal.timeout(4000)});
   const body=await r.json();assert.equal(r.status,expected,route+': '+JSON.stringify(body));return body;
  }
  // An invalid optional model must not stop the stable chat.
  fs.mkdirSync(path.join(tmp,'data'),{recursive:true});
  fs.writeFileSync(path.join(tmp,'data','conditional-local.json'),'{invalid');
  await boot();
  await call('/api/language',{model:'conditional',prompt:'oi'},503);
  for(const route of ['/','/dataset','/corpus-review','/rhythm.js']){
   const r=await fetch(base+route,{signal:AbortSignal.timeout(4000)});assert.equal(r.status,200,route);assert.ok((await r.text()).length>100);
  }
  const first=await call('/api/chat',{message:'oi',mode:'normal'});assert.equal(typeof first.reply,'string');assert.ok(first.reply.length);assert.equal(typeof first.turnId,'string');
  const check=await call('/api/chat',{message:'tudo bem?',mode:'normal',experimental:true});assert.equal(check.method,'social-checkin');
  const after=await call('/api/chat',{message:'esta bem ?',mode:'normal'});assert.equal(after.intent,'estado_assistente');
  const topic=await call('/api/chat',{message:'vamos falar de música',mode:'normal',experimental:true});assert.notEqual(topic.method,'neural-dialogue-ranked');
  const follow=await call('/api/chat',{message:'rock',mode:'normal'});assert.equal(follow.intent,'continuidade');
  const otherText=await call('/api/chat',{message:'zzzzzz qqqqqq',mode:'normal'});assert.equal(otherText.intent,'desconhecido');assert.equal(otherText.topic,null);
  const remember=await call('/api/chat',{message:'Lembre que aprendi Python',mode:'normal'});assert.equal(remember.intent,'episodio');
  const records=await call('/api/memory/list',{mode:'normal',query:'Python'});assert.ok(records.entries.some(r=>r.type==='event'));
  await call('/api/memory/save',{id:first.turnId,mode:'normal'});
  assert.ok((await call('/api/memory/list',{mode:'normal',type:'turn'})).entries.some(r=>r.id===first.turnId));
  const learned=await call('/api/learn',{message:'teste exclusivo de aprendizagem',reply:'Resposta de teste.',mode:'normal'});assert.ok(learned.entry);
  assert.equal((await call('/api/chat',{message:'teste exclusivo de aprendizagem',mode:'normal'})).reply,'Resposta de teste.');
  const other=(await call('/api/characters/create',{name:'Teste',greeting:'Ola!',profile:'direta'})).character;
  assert.equal((await call('/api/characters/history',{characterId:other.id})).history.length,0);
  assert.equal((await call('/api/memory/list',{characterId:other.id,mode:'normal'})).total,0);
  await call('/api/chat',{message:'oi',characterId:other.id,mode:'normal'});
  await call('/api/reset',{characterId:other.id});
  assert.equal((await call('/api/characters/history',{characterId:other.id})).history.length,0);
  assert.ok((await call('/api/history')).history.length>=3);
  await call('/api/chat',{message:'oi'},403,'https://example.com');
  await stop(child);child=null;await boot();
  assert.equal((await call('/api/chat',{message:'teste exclusivo de aprendizagem',mode:'normal'})).reply,'Resposta de teste.');
  assert.ok((await call('/api/memory/list',{mode:'normal',query:'Python'})).total>=1);
 }finally{await stop(child);fs.rmSync(tmp,{recursive:true,force:true,maxRetries:5,retryDelay:200});}
});
