'use strict';
const path=require('node:path');
const ROOT=path.resolve(__dirname,'..');
module.exports=Object.freeze({ROOT,DATA:path.join(ROOT,'data'),WEB:path.join(ROOT,'web'),RESOURCES:path.join(ROOT,'resources')});
