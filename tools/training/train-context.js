'use strict';
const {DATA,RESOURCES}=require('../../src/paths');
const fs=require('node:fs'),path=require('node:path');
const network=require('../../research/legacy/context-network.js');
const model=network.train();console.log(model.training);
if(process.argv.includes('--write'))fs.writeFileSync(path.join(RESOURCES,'research/context-model.json'),JSON.stringify(model)+'\n');
