'use strict';
const {DATA,RESOURCES}=require('../../src/paths');
const fs=require('node:fs'),path=require('node:path');
const ds=require('../../research/legacy/dataset.js'),nn=require('../../research/legacy/conditional-language.js');
const base=require('../../resources/research/conditional-data.json'),extra=require('../../resources/research/dataset-extra.json'),evaluation=require('../../resources/research/dataset-evaluation.json');
const [command='check',...args]=process.argv.slice(2);
const target=path.join(DATA,'conditional-local.json');
try{
 if(!['check','train','evaluate'].includes(command)||args.length>1)throw Error('Uso: node tools/training/dataset-cli.js check|train|evaluate [arquivo.json]');
 let custom=[];if(args[0]){if(fs.statSync(args[0]).size>ds.limits.bytes)throw Error('Arquivo acima de 256 KiB.');custom=JSON.parse(fs.readFileSync(args[0],'utf8'));}
 const merged=args[0]?ds.merge(base,extra,custom):ds.merge(base,extra);
 console.log(merged.stats);
 if(command==='train'){
  const models=nn.trainAll(merged.groups,{epochs:35});
  const report=ds.evaluate(nn.create(merged.groups,models),merged.groups,evaluation);
  console.table(Object.entries(models).map(([mode,m])=>({mode,...m.training})));console.table(report.results);
  if(!Object.values(models).every(m=>Number.isFinite(m.training.after)&&m.training.after<m.training.before))throw Error('Treinamento não passou na validação de perda.');
  fs.mkdirSync(path.dirname(target),{recursive:true});fs.writeFileSync(target+'.tmp',JSON.stringify({version:1,groups:merged.groups,models}),{mode:0o600});fs.renameSync(target+'.tmp',target);
  console.log('Modelo local salvo. Reinicie o servidor para usar. A avaliação mede reconhecimento lexical, não qualidade geral.');
 }else if(command==='evaluate'){
  if(args[0])throw Error('Avalie o modelo local já treinado, sem informar arquivo.');
  const bundle=fs.existsSync(target)?JSON.parse(fs.readFileSync(target,'utf8')):{groups:merged.groups,models:require('../../resources/research/dataset-expanded-models.json')};
  const report=ds.evaluate(nn.create(bundle.groups,bundle.models),bundle.groups,evaluation);
  console.table(report.results);console.log('Acertos: '+report.correct+'/'+report.eligible+'; sobreposição excluída: '+report.overlap);
 }
}catch(e){console.error(e.message);process.exitCode=1;}
