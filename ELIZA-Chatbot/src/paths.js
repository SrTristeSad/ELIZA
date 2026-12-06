'use strict';
const fs=require('node:fs');
const path=require('node:path');
const ROOT=path.resolve(__dirname,'..');
function hasPrivateFiles(dir){
 return fs.existsSync(dir)&&fs.readdirSync(dir).some(name=>name!=='README.md'&&name!=='.gitkeep');
}
function resolveData(root){
 const current=path.join(root,'data'),parent=path.dirname(root);
 // Legacy compatibility only inside the two-product repository.
 if(path.basename(root)!=='ELIZA-Chatbot'||!fs.existsSync(path.join(parent,'ELIZA-Studio','README.md')))return current;
 const legacy=path.join(parent,'data');
 if(!hasPrivateFiles(legacy))return current;
 if(hasPrivateFiles(current))throw Error('Existem dados nas pastas antiga e nova. Faça backup das duas e escolha manualmente uma antes de iniciar.');
 return legacy;
}
module.exports=Object.freeze({ROOT,DATA:resolveData(ROOT),WEB:path.join(ROOT,'web'),RESOURCES:path.join(ROOT,'resources'),resolveData});
