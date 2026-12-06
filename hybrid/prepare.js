'use strict';
const fs=require('node:fs'),path=require('node:path'),api=require('../corpus');
const rows=api.validate(require('../corpus-original.json')).filter(r=>r.mode==='normal'&&r.category!=='conhecimento');
const split=api.split(rows);
if(Object.values(split).some(s=>!s.length))throw Error('Conjuntos vazios.');
const file=process.argv[2];if(!file)throw Error('Informe arquivo de saída.');
fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file,JSON.stringify(split),{flag:'wx'});
console.log(Object.fromEntries(Object.entries(split).map(([k,v])=>[k,v.length])));
