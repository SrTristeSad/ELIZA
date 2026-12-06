'use strict';
const fs=require('node:fs'),path=require('node:path');
const network=require('./context-network');
const model=network.train();console.log(model.training);
if(process.argv.includes('--write'))fs.writeFileSync(path.join(__dirname,'context-model.json'),JSON.stringify(model)+'\n');
