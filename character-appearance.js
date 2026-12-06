'use strict';

function makeAppearance(){
 const themes=['dark','light'],accents=['violeta','azul','verde','rosa','ambar'];
 const symbols=['initial','star','moon','heart','robot','flower'];
 const defaults=()=>({theme:'dark',accent:'violeta',symbol:'initial',avatar:''});
 function validPNG(value){
  if(typeof value!=='string'||value.length>88000||!/^data:image\/png;base64,[A-Za-z0-9+/]+={0,2}$/.test(value))return false;
  const b=value.slice(22);if(b.length%4!==0)return false;
  // Inspect the PNG signature and IHDR without decoding the entire image.
  const abc='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/',bytes=[];
  for(let i=0;i<32;i+=4){const a=abc.indexOf(b[i]),c=abc.indexOf(b[i+1]),d=abc.indexOf(b[i+2]),e=abc.indexOf(b[i+3]);if(Math.min(a,c,d,e)<0)return false;bytes.push((a<<2)|(c>>4),((c&15)<<4)|(d>>2),((d&3)<<6)|e);}
  const prefix=[137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82];
  if(!prefix.every((v,i)=>bytes[i]===v))return false;
  const size=i=>bytes[i]*16777216+bytes[i+1]*65536+bytes[i+2]*256+bytes[i+3];
  return size(16)>0&&size(16)<=128&&size(20)>0&&size(20)<=128;
 }
 function validate(value){
  if(value===undefined)return defaults();
  if(!value||typeof value!=='object'||Array.isArray(value))throw new RangeError('Aparência inválida.');
  const out={theme:value.theme??'dark',accent:value.accent??'violeta',symbol:value.symbol??'initial',avatar:value.avatar??''};
  if(!themes.includes(out.theme)||!accents.includes(out.accent)||!symbols.includes(out.symbol))throw new RangeError('Tema, cor ou símbolo inválido.');
  if(out.avatar!==''&&!validPNG(out.avatar))throw new RangeError('Avatar deve ser PNG local de até 128 × 128 pixels e aproximadamente 64 KiB.');
  return out;
 }
 return {themes,accents,symbols,defaults,validate,validPNG};
}

module.exports=makeAppearance();
