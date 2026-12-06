'use strict';
const http=require('node:http'), fs=require('node:fs'), path=require('node:path');
const {respond,learning,normalize}=require('./engine');
const {makeLanguage}=require('./language');
const language=makeLanguage(require('./language-corpus.json'));
const neuralLanguage=require('./neural-language').create(require('./language-corpus.json'),require('./neural-language-models.json'));
const dataset=require('./dataset');
const expanded=dataset.merge(require('./conditional-data.json'),require('./dataset-extra.json'));
const localModel=path.join(__dirname,'data','conditional-local.json');
const bundle=fs.existsSync(localModel)?JSON.parse(fs.readFileSync(localModel,'utf8')):{version:1,groups:expanded.groups,models:require('./dataset-expanded-models.json')};
if(bundle.version!==1)throw Error('Modelo local incompatível.');
const conditional=require('./conditional-language').create(dataset.validate(bundle.groups).groups,bundle.models);
const contextData=require('./context-data.json');
const contextual=require('./contextual').makeContextual(require('./text').canonical,contextData.topics,require('./composition.json'),contextData.commands,require('./context-network'),require('./context-model.json'));
const file=path.join(__dirname,'data','local.json');
let state={facts:{},history:[]};
if(fs.existsSync(file)) state=JSON.parse(fs.readFileSync(file,'utf8'));
function save(){fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file+'.tmp',JSON.stringify(state,null,2),{mode:0o600});fs.renameSync(file+'.tmp',file);}
const port=Number(process.env.PORT||3000);
const server=http.createServer(async(req,res)=>{
  res.setHeader('Cache-Control','no-store');
  res.setHeader('X-Content-Type-Options','nosniff');
  function json(code,obj){res.writeHead(code,{'Content-Type':'application/json; charset=utf-8'});res.end(JSON.stringify(obj));}
  try{
    if(!['127.0.0.1:'+port,'localhost:'+port].includes(req.headers.host)) return json(403,{error:'Host inválido'});
    if(req.method==='GET' && req.url==='/'){res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});return res.end(fs.readFileSync(path.join(__dirname,'index.html')));}
    if(req.method==='GET' && req.url==='/dataset'){res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});return res.end(fs.readFileSync(path.join(__dirname,'dataset.html')));}
    if(req.method==='GET' && req.url==='/api/dataset/example')return json(200,require('./dataset-extra.json'));
    if(req.method==='GET' && req.url==='/api/history') return json(200,{history:state.history,profile:state.profile||'equilibrada'});
    if(req.method==='POST' && ['/api/chat','/api/reset','/api/learn','/api/learn/list','/api/learn/remove','/api/language','/api/dataset/validate'].includes(req.url)){
      if(!['http://127.0.0.1:'+port,'http://localhost:'+port].includes(req.headers.origin) || !req.headers['content-type']?.startsWith('application/json')) return json(403,{error:'Origem inválida'});
      let body='';for await(const chunk of req){body+=chunk;if(Buffer.byteLength(body)>(req.url==='/api/dataset/validate'?dataset.limits.bytes:8192))return json(413,{error:'Mensagem longa demais'});}
      let data;try{data=JSON.parse(body);}catch{return json(400,{error:'JSON inválido'});}
      if(!data||typeof data!=='object'||Array.isArray(data))return json(400,{error:'Dados inválidos'});
      if(req.url==='/api/dataset/validate'){
        try{return json(200,dataset.merge(expanded.groups,data.groups).stats);}catch(err){if(err instanceof RangeError)return json(400,{error:err.message});throw err;}
      }
      if(req.url==='/api/language'){
        try{
          const model=data.model??'trigram';
          if(!['trigram','neural','conditional'].includes(model))return json(400,{error:'Modelo inválido'});
          return json(200,(model==='conditional'?conditional:model==='neural'?neuralLanguage:language).generate(data));
        }
        catch(err){if(err instanceof RangeError)return json(400,{error:err.message});throw err;}
      }
      if(req.url.startsWith('/api/learn')){
        try{
          if(req.url==='/api/learn/list')return json(200,{entries:learning.list(state,data.mode,data.adult)});
          // Validate before writing and commit only after a successful save.
          const next=JSON.parse(JSON.stringify(state));
          const result=req.url==='/api/learn'?{entry:learning.teach(next,data)}:{removed:learning.remove(next,data)};
          const previous=state;state=next;
          try{save();}catch(err){state=previous;throw err;}
          return json(200,result);
        }catch(err){if(err instanceof RangeError)return json(400,{error:err.message});throw err;}
      }
      if(req.url==='/api/reset'){const previous=state;state={facts:{},history:[]};try{save();}catch(err){state=previous;throw err;}return json(200,{ok:true});}
      if(typeof data.message!=='string'||!normalize(data.message)||data.message.length>2000)return json(400,{error:'Mensagem inválida'});
      const next=JSON.parse(JSON.stringify(state));const snapshot=contextual.capture(next,data);
      const result=contextual.adapt(conditional.adapt(respond(data.message,next,data.mode,data.adult,data.profile),next,data),next,snapshot);const previous=state;state=next;try{save();}catch(err){state=previous;throw err;}return json(200,result);
    }
    json(404,{error:'Não encontrado'});
  }catch(err){json(500,{error:'Não foi possível concluir a operação.'});}
});
server.listen(port,'127.0.0.1',()=>console.log('ELIZA: http://127.0.0.1:'+port));
