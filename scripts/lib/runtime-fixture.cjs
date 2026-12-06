'use strict';
const fs=require('node:fs');
const path=require('node:path');
// Copy only shipped application code; never copy private data or training outputs.
function copyRuntime(root,target){
 for(const file of ['server.js','package.json'])fs.copyFileSync(path.join(root,file),path.join(target,file));
 for(const dir of ['src','web','resources','research/legacy'])fs.cpSync(path.join(root,dir),path.join(target,dir),{recursive:true});
}
module.exports={copyRuntime};
