'use strict';
const http=require('node:http'), fs=require('node:fs'), path=require('node:path');
const {respond}=require('./engine');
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
    if(req.method==='GET' && req.url==='/api/history') return json(200,{history:state.history,profile:state.profile||'equilibrada'});
    if(req.method==='POST' && ['/api/chat','/api/reset'].includes(req.url)){
      if(!['http://127.0.0.1:'+port,'http://localhost:'+port].includes(req.headers.origin) || !req.headers['content-type']?.startsWith('application/json')) return json(403,{error:'Origem inválida'});
      let body='';for await(const chunk of req){body+=chunk;if(Buffer.byteLength(body)>8192)return json(413,{error:'Mensagem longa demais'});}
      const data=JSON.parse(body);
      if(req.url==='/api/reset'){state={facts:{},history:[]};save();return json(200,{ok:true});}
      if(typeof data.message!=='string'||!data.message.trim()||data.message.length>2000)return json(400,{error:'Mensagem inválida'});
      const result=respond(data.message,state,data.mode,data.adult,data.profile);save();return json(200,result);
    }
    json(404,{error:'Não encontrado'});
  }catch(err){json(500,{error:'Não foi possível concluir a operação.'});}
});
server.listen(port,'127.0.0.1',()=>console.log('ELIZA: http://127.0.0.1:'+port));
