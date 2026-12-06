'use strict';
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),assert=require('node:assert/strict');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function main(){
 const root=path.resolve(__dirname,'..'),tmp=fs.mkdtempSync(path.join(os.tmpdir(),'eliza-browser-'));
 let child,browser,logs='';
 try{
  for(const e of fs.readdirSync(root,{withFileTypes:true}))if(e.isFile()&&/\.(js|json|html)$/.test(e.name))fs.copyFileSync(path.join(root,e.name),path.join(tmp,e.name));
  const socket=net.createServer();await new Promise((r,j)=>{socket.once('error',j);socket.listen(0,'127.0.0.1',r);});const port=socket.address().port;await new Promise(r=>socket.close(r));
  const base='http://127.0.0.1:'+port;child=spawn(process.execPath,['server.js'],{cwd:tmp,env:{...process.env,PORT:String(port)},stdio:['ignore','pipe','pipe']});
  child.stdout.on('data',d=>logs+=d);child.stderr.on('data',d=>logs+=d);
  let ready=false;for(let i=0;i<80;i++){try{if((await fetch(base+'/api/characters',{signal:AbortSignal.timeout(500)})).ok){ready=true;break;}}catch{}await sleep(100);}
  assert.ok(ready,'Server did not start: '+logs);
  browser=await chromium.launch({headless:true,channel:'chrome'});
  const page=await browser.newPage({viewport:{width:1280,height:800}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base);await page.locator('#send:not([disabled])').waitFor();await page.locator('#character-title').waitFor();
  const message=page.locator('#message');await message.fill('tudo bem?');await message.press('Enter');
  await page.locator('.msg.user').filter({hasText:'tudo bem?'}).waitFor();await page.locator('#send:not([disabled])').waitFor();
  assert.ok((await page.locator('.msg.bot .message-text').last().innerText()).length>0);
  assert.equal(await message.inputValue(),'');assert.equal(await page.locator('#experimental').count(),0);
  await page.reload();await page.locator('.msg.user').filter({hasText:'tudo bem?'}).waitFor();
  await page.setViewportSize({width:390,height:844});await page.waitForFunction(()=>document.body.dataset.sidebar==='closed');
  await page.locator('#sidebar-toggle').click();assert.equal(await page.locator('#sidebar-toggle').getAttribute('aria-expanded'),'true');
  await page.locator('#close-sidebar').click();assert.equal(await page.locator('#sidebar-toggle').getAttribute('aria-expanded'),'false');
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'mobile horizontal overflow');
  assert.deepEqual(errors,[]);console.log('Browser smoke: desktop, mobile, send, persistence, sidebar; no page errors.');
 }finally{if(browser)await browser.close();if(child&&child.exitCode===null&&child.signalCode===null){const exited=new Promise(r=>child.once('exit',r));child.kill();await exited;}fs.rmSync(tmp,{recursive:true,force:true,maxRetries:5,retryDelay:200});}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
