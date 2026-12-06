'use strict';
const fs=require('node:fs'),path=require('node:path');
const nn=require('./neural-language'),corpus=require('./language-corpus.json');
const models=nn.trainAll(corpus);
console.table(Object.entries(models).map(([topic,m])=>({topic,vocab:m.vocab.length,before:m.training.before.loss,after:m.training.after.loss,accuracy:m.training.after.accuracy,tokens:m.training.after.tokens})));
if(process.argv.includes('--write'))fs.writeFileSync(path.join(__dirname,'neural-language-models.json'),JSON.stringify(models)+'\n');
