'use strict';
const {makeLanguage}=require('../../research/legacy/language.js');
const language=makeLanguage(require('../../resources/research/language-corpus.json'));
console.table(language.available());
const topic=process.argv[2]||'cotidiano';
try{const result=language.generate({topic});console.log(result.text||result.reason);}
catch(error){console.error(error.message);process.exitCode=1;}
