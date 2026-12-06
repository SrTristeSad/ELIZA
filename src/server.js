'use strict';
const http=require('node:http'), fs=require('node:fs'), path=require('node:path');
const {DATA,WEB}=require('./paths');
const {respond,learning,normalize}=require('./chat/engine.js');
const corpusAPI=require('./chat/corpus.js');
const corpusLocal=path.join(DATA,'corpus-reviewed.json');
const corpus=corpusAPI.create([...require('../resources/corpus/corpus-original.json'),...(fs.existsSync(corpusLocal)?JSON.parse(fs.readFileSync(corpusLocal,'utf8')):[])]);
// Research engines are not part of the conversation pipeline and load only on demand.
const dataset=require('../research/legacy/dataset.js');
let expanded,labModels;
function getExpanded(){return expanded??=dataset.merge(require('../resources/research/conditional-data.json'),require('../resources/research/dataset-extra.json'));}
function getLabModel(model){
  labModels??=new Map();
  if(labModels.has(model))return labModels.get(model);
  let generator;
  if(model==='trigram')generator=require('../research/legacy/language.js').makeLanguage(require('../resources/research/language-corpus.json'));
  else if(model==='neural')generator=require('../research/legacy/neural-language.js').create(require('../resources/research/language-corpus.json'),require('../resources/research/neural-language-models.json'));
  else{
    const local=path.join(DATA,'conditional-local.json');
    const bundle=fs.existsSync(local)?JSON.parse(fs.readFileSync(local,'utf8')):{version:1,groups:getExpanded().groups,models:require('../resources/research/dataset-expanded-models.json')};
    if(bundle.version!==1)throw new RangeError('Modelo experimental incompatível.');
    generator=require('../research/legacy/conditional-language.js').create(dataset.validate(bundle.groups).groups,bundle.models);
  }
  labModels.set(model,generator);return generator;
}
const file=path.join(DATA,'local.json');
const {characters}=require('./characters/characters.js');
const characterStyle=require('./characters/character-style.js');
const longMemory=require('./memory/long-memory.js');
const {randomUUID}=require('node:crypto');
let db=characters.migrate(fs.existsSync(file)?JSON.parse(fs.readFileSync(file,'utf8')):{facts:{},history:[]});
function commit(next){fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file+'.tmp',JSON.stringify(next,null,2),{mode:0o600});fs.renameSync(file+'.tmp',file);db=next;}
const clone=()=>JSON.parse(JSON.stringify(db));
function history(id){const c=characters.get(db,id);return {history:c.state.history||[],profile:characters.publicCard(c).profile,character:characters.publicCard(c)};}
const port=Number(process.env.PORT||3000);
if(!Number.isInteger(port)||port<1||port>65535)throw new Error('PORT deve ser um inteiro de 1 a 65535.');
const server=http.createServer(async(req,res)=>{
  res.setHeader('Cache-Control','no-store');
  res.setHeader('X-Content-Type-Options','nosniff');
  function json(code,obj){res.writeHead(code,{'Content-Type':'application/json; charset=utf-8'});res.end(JSON.stringify(obj));}
  try{
    if(!['127.0.0.1:'+port,'localhost:'+port].includes(req.headers.host)) return json(403,{error:'Host inválido'});
    if(req.method==='GET' && req.url==='/'){res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});return res.end(fs.readFileSync(path.join(WEB,'index.html')));}
    if(req.method==='GET' && req.url==='/rhythm.js'){res.writeHead(200,{'Content-Type':'application/javascript; charset=utf-8'});return res.end(fs.readFileSync(path.join(WEB,'rhythm.js')));}
    if(req.method==='GET' && req.url==='/corpus-review'){res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});return res.end(fs.readFileSync(path.join(WEB,'corpus-review.html')));}
    if(req.method==='GET' && req.url==='/dataset'){res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});return res.end(fs.readFileSync(path.join(WEB,'dataset.html')));}
    if(req.method==='GET' && req.url==='/api/dataset/example')return json(200,require('../resources/research/dataset-extra.json'));
    if(req.method==='GET' && req.url==='/api/history')return json(200,history('eliza'));
    if(req.method==='GET' && req.url==='/api/characters')return json(200,{characters:characters.list(db)});
    if(req.method==='POST' && ['/api/chat','/api/reset','/api/learn','/api/learn/list','/api/learn/remove','/api/language','/api/dataset/validate','/api/characters/create','/api/characters/update','/api/characters/remove','/api/characters/history','/api/characters/export','/api/characters/import','/api/memory/list','/api/memory/save','/api/memory/update','/api/memory/remove'].includes(req.url)){
      if(!['http://127.0.0.1:'+port,'http://localhost:'+port].includes(req.headers.origin) || !req.headers['content-type']?.startsWith('application/json')) return json(403,{error:'Origem inválida'});
      req.setEncoding('utf8');let body='';for await(const chunk of req){body+=chunk;if(Buffer.byteLength(body)>(req.url==='/api/dataset/validate'?dataset.limits.bytes:req.url.startsWith('/api/characters/')?131072:req.url.startsWith('/api/memory/')?32768:8192))return json(413,{error:'Mensagem longa demais'});}
      let data;try{data=JSON.parse(body);}catch{return json(400,{error:'JSON inválido'});}
      if(!data||typeof data!=='object'||Array.isArray(data))return json(400,{error:'Dados inválidos'});
      if(req.url==='/api/dataset/validate'){
        try{return json(200,dataset.merge(getExpanded().groups,data.groups).stats);}catch(err){if(err instanceof RangeError)return json(400,{error:err.message});throw err;}
      }
      if(req.url==='/api/language'){
        try{
          const model=data.model??'trigram';
          if(!['trigram','neural','conditional'].includes(model))return json(400,{error:'Modelo inválido'});
          return json(200,getLabModel(model).generate(data));
        }
        catch(err){if(err instanceof RangeError)return json(400,{error:err.message});console.warn('Laboratório indisponível:',err?.name);return json(503,{error:'Modelo experimental indisponível. O chat continua funcionando.'});}
      }
      if(req.url.startsWith('/api/characters/')){
        try{
          if(req.url==='/api/characters/history')return json(200,history(data.characterId));
          if(req.url==='/api/characters/export')return json(200,characters.exportCard(db,data.characterId));
          if(!['/api/characters/create','/api/characters/import'].includes(req.url)&&typeof data.characterId!=='string')throw new RangeError('Selecione um personagem.');
          const next=clone();
          const result=req.url==='/api/characters/import'?{character:characters.importCard(next,data.card)}:req.url==='/api/characters/create'?{character:characters.create(next,data)}:req.url==='/api/characters/update'?{character:characters.update(next,data.characterId,data)}:{removed:characters.remove(next,data.characterId)};
          commit(next);return json(200,result);
        }catch(err){if(err instanceof RangeError)return json(400,{error:err.message});throw err;}
      }
      let selected;
      try{selected=characters.get(db,data.characterId);}catch(err){if(err instanceof RangeError)return json(400,{error:err.message});throw err;}
      if(req.url.startsWith('/api/memory/')){
        try{
          if(req.url==='/api/memory/list')return json(200,longMemory.list(selected.state,data));
          const next=clone(),state=characters.get(next,selected.id).state;
          let result;
          if(req.url==='/api/memory/save'){const turn=(state.history||[]).find(t=>t.id===data.id);result=longMemory.saveTurn(state,turn,data.mode,data.adult);}
          else result=req.url==='/api/memory/update'?longMemory.update(state,data):longMemory.remove(state,data);
          if(result.saved!==false)commit(next);return json(200,result);
        }catch(err){if(err instanceof RangeError)return json(400,{error:err.message});throw err;}
      }
      if(req.url.startsWith('/api/learn')){
        try{
          if(req.url==='/api/learn/list')return json(200,{entries:learning.list(selected.state,data.mode,data.adult)});
          // Validate before writing and commit only after a successful save.
          const next=clone(),state=characters.get(next,selected.id).state;
          const result=req.url==='/api/learn'?{entry:learning.teach(state,data)}:{removed:learning.remove(state,data)};
          commit(next);
          return json(200,result);
        }catch(err){if(err instanceof RangeError)return json(400,{error:err.message});throw err;}
      }
      if(req.url==='/api/reset'){const next=clone();characters.reset(next,selected.id);commit(next);return json(200,{ok:true});}
      if(typeof data.message!=='string'||!normalize(data.message)||data.message.length>2000)return json(400,{error:'Mensagem inválida'});
      const next=clone(),card=characters.get(next,selected.id),state=card.state;
      const base=respond(data.message,state,data.mode,data.adult,data.profile,corpus);
      const result=characterStyle.apply(card,characters.adapt(card,base),data);
      const last=state.history.at(-1);if(last)Object.assign(last,{id:randomUUID(),reply:result.reply,intent:result.intent,topic:result.topic,mood:result.mood,method:result.method,composed:result.composed});const archived=last?longMemory.autoSave(state,last,data):null;commit(next);return json(200,{...result,turnId:last?.id,archived});
    }
    json(404,{error:'Não encontrado'});
  }catch(err){console.error('Falha interna:',err?.code||err?.name||'Error');if(!res.headersSent)json(500,{error:'Não foi possível concluir a operação.'});else res.destroy();}
});
server.on('error',err=>{console.error(err.code==='EADDRINUSE'?'Porta '+port+' em uso. Feche outra instância da ELIZA ou defina outra PORT.':'Erro ao iniciar servidor: '+(err.code||err.message));process.exitCode=1;});
server.listen(port,'127.0.0.1',()=>console.log('ELIZA: http://127.0.0.1:'+port));
