'use strict';
const {DATA,RESOURCES}=require('../../src/paths');
const fs=require('node:fs'),path=require('node:path');
const nn=require('../../research/legacy/conditional-language.js'),data=require('../../resources/research/conditional-data.json');
const models=nn.trainAll(data);
console.table(Object.entries(models).map(([mode,m])=>({mode,...m.training})));
const lab=nn.create(data,models);
for(const g of data)console.log(g.evaluation,lab.generate({prompt:g.evaluation,mode:g.mode,adult:true}));
if(process.argv.includes('--write'))fs.writeFileSync(path.join(RESOURCES,'research/conditional-models.json'),JSON.stringify(models)+'\n');
