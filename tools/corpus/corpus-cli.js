'use strict';
const {DATA,RESOURCES}=require('../../src/paths');
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),readline=require('node:readline');
const api=require('../../src/chat/corpus.js'),sources=require('../../resources/corpus/corpus-sources.json'),base=require('../../resources/corpus/corpus-original.json');
const root=DATA,target=path.join(root,'corpus-reviewed.json');
function write(file,obj){fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file+'.tmp',JSON.stringify(obj,null,2),{mode:0o600});fs.renameSync(file+'.tmp',file);}
function readJSON(file){if(fs.statSync(file).size>16000000)throw Error('Arquivo acima de 16 MB.');return JSON.parse(fs.readFileSync(file,'utf8'));}
async function oasst(file,lang='pt'){
 if(!['pt','en'].includes(lang))throw Error('Idioma deve ser pt ou en.');
 if(!file)throw Error('Informe o arquivo ready.messages.jsonl.gz ou JSONL.');
 if(fs.statSync(file).size>80000000)throw Error('Arquivo acima de 80 MB.');
 const stream=fs.createReadStream(file),input=file.endsWith('.gz')?stream.pipe(zlib.createGunzip()):stream;
 const rl=readline.createInterface({input,crlfDelay:Infinity});const map=new Map();let count=0;
 for await(const line of rl){if(++count>250000)throw Error('Limite de linhas excedido.');if(line.length>1000000)throw Error('Linha muito longa.');if(!line.trim())continue;const row=JSON.parse(line);if(row.lang===lang&&!row.deleted&&row.review_result!==false&&typeof row.message_id==='string'&&typeof row.message_tree_id==='string'&&typeof row.text==='string'&&row.text.length<=1000)map.set(row.message_id,row);}
 const out=[];let rejected=0;
 for(const r of map.values()){
  if(r.role!=='assistant'||(r.rank!==null&&r.rank!==undefined&&r.rank!==0))continue;
  const p=map.get(r.parent_id);if(p?.role!=='prompter'||p.message_tree_id!==r.message_tree_id)continue;
  const row={id:'oasst1-'+r.message_id,group:r.message_tree_id,source:'oasst1',mode:'normal',category:'importado',prompt:p.text,reply:r.text,reviewed:false};
  try{out.push(...api.validate([row],{reviewed:false}));}catch{rejected++;}
  if(out.length>=api.limit)break;
 }
 const output=path.join(root,lang==='en'?'corpus-candidates-oasst1-en.json':'corpus-candidates-oasst1.json');write(output,out.map(row=>({...row,language:lang==='en'?'en':'pt-BR'})));console.log({source:'oasst1',candidates:out.length,rejected,output,reviewed:false});console.log('Revise cada par, descarte conteúdo inadequado e marque reviewed:true apenas nos aprovados. Não é ativado automaticamente.');
}
async function main(){
 const [cmd='stats',file,lang]=process.argv.slice(2);
 if(cmd==='sources'){console.table(sources);return;}
 if(cmd==='import-oasst'){await oasst(file,lang);return;}
 if(cmd==='activate'){
  if(!file)throw Error('Informe um arquivo JSON revisado.');
  const custom=api.validate(readJSON(file));const merged=api.validate([...base,...custom]);write(target,custom);console.log({active:merged.length,custom:custom.length});console.log('Reinicie o servidor. A revisão humana e a autorização de uso são obrigatórias.');return;
 }
 if(cmd==='stats'){const data=api.validate([...base,...(fs.existsSync(target)?readJSON(target):[])]),split=api.split(data);console.log({total:data.length,byMode:Object.fromEntries(['normal','romantico','flerte'].map(m=>[m,data.filter(r=>r.mode===m).length])),split:Object.fromEntries(Object.entries(split).map(([k,v])=>[k,v.length]))});return;}
 if(cmd==='split'){if(!file)throw Error('Informe JSON revisado.');const data=api.validate(readJSON(file));const parts=api.split(data);for(const [name,rows] of Object.entries(parts))write(path.join(root,'corpus-'+name+'.json'),rows);console.log(Object.fromEntries(Object.entries(parts).map(([k,v])=>[k,v.length])));return;}
 throw Error('Uso: node tools/corpus/corpus-cli.js sources|stats|import-oasst arquivo [pt|en]|activate arquivo|split arquivo');
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
