'use strict';
// Export the frozen authorial demonstration dataset, without requiring the Chatbot.
const fs=require('node:fs'),path=require('node:path');
const source=path.resolve(__dirname,'../../datasets/seed.json');
const file=process.argv[2];
if(!file)throw Error('Informe o arquivo de saída.');
const data=JSON.parse(fs.readFileSync(source,'utf8'));
const splits=['train','validation','test'];
if(!splits.every(k=>Array.isArray(data[k]))||splits.reduce((n,k)=>n+data[k].length,0)!==336)throw Error('Base de demonstração inválida.');
fs.mkdirSync(path.dirname(path.resolve(file)),{recursive:true});
fs.copyFileSync(source,file,fs.constants.COPYFILE_EXCL);
console.log(JSON.stringify({source:'datasets/seed.json',pairs:336,splits:Object.fromEntries(splits.map(k=>[k,data[k].length]))}));
