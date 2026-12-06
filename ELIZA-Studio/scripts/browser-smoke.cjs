'use strict';
const {chromium}=require('playwright'),{spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),assert=require('node:assert/strict');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function main(){
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),'studio-browser-'));
 let child,browser,logs='';
 try{
  fs.cpSync('studio',path.join(temp,'studio'),{recursive:true});
  fs.cpSync('datasets',path.join(temp,'datasets'),{recursive:true});
  child=spawn(process.env.PYTHON||'python',['-m','studio.visual.server','--port','0','--no-browser'],{cwd:temp,stdio:['ignore','pipe','pipe']});
  child.stdout.on('data',d=>logs+=d);child.stderr.on('data',d=>logs+=d);
  let url;for(let i=0;i<80;i++){url=logs.match(/http:\/\/127\.0\.0\.1:\d+/)?.[0];if(url)break;await sleep(100);}
  assert.ok(url,logs);
  browser=await chromium.launch({channel:'chrome',headless:true});
  const page=await browser.newPage({viewport:{width:1100,height:800}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
  await page.goto(url);await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('pronto'));
  for(const [title,source,text] of [['Receita','Caderno A','Misture a farinha. Acrescente água.'],['Poema','Caderno B','O vento passa pela janela.'],['Artigo','Caderno C','A biblioteca fica na praça.']]){
   await page.locator('#lib-title').fill(title);await page.locator('#lib-source').fill(source);await page.locator('#lib-text').fill(text);await page.locator('#lib-save').click();
   await page.waitForFunction(t=>Array.from(document.querySelectorAll('#lib-documents strong')).some(e=>e.textContent===t),title);
   await page.locator('.lib-doc').filter({hasText:title}).getByRole('button',{name:'Revisar'}).click();
   await page.locator('#lib-approve').click();
   await page.waitForFunction(t=>Array.from(document.querySelectorAll('.lib-doc')).some(e=>e.textContent.includes(t)&&e.textContent.includes('Aprovado')),title);
  }
  await page.locator('#lib-prepare').click();await page.locator('#lib-export:not([disabled])').waitFor();
  await page.locator('[data-tab=import]').click();
  await page.locator('#format').selectOption('dialogue');
  await page.locator('#text').fill('Usuário: Oi\nELIZA: Olá!\n\nUsuário: Tudo bem?\nELIZA: Tudo certo.\n\nUsuário: Tchau\nELIZA: Até logo!');
  await page.locator('#import-btn').click();await page.waitForFunction(()=>document.querySelector('#pending').textContent==='3');
  await page.locator('#approve-all').click();await page.waitForFunction(()=>document.querySelector('#approved').textContent==='3');
  await page.locator('[data-tab=prepare]').click();await page.locator('#prepare-btn').click();await page.locator('#export-prepared:not([disabled])').waitFor();
  const download=page.waitForEvent('download');await page.locator('#export-prepared').click();assert.equal((await download).suggestedFilename(),'eliza-prepared.zip');
  await page.reload();await page.waitForFunction(()=>document.querySelector('#approved').textContent==='3');
  await page.waitForFunction(()=>document.querySelector('#lib-total').textContent==='3');
  await page.setViewportSize({width:390,height:844});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  assert.deepEqual(errors,[]);console.log('Studio browser: import, review, prepare, ZIP, persistence, mobile.');
 }finally{if(browser)await browser.close();if(child&&child.exitCode===null&&child.signalCode===null){const exited=new Promise(r=>child.once('exit',r));child.kill();await exited;}fs.rmSync(temp,{recursive:true,force:true,maxRetries:5,retryDelay:200});}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
