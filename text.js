'use strict';
function normalize(text){return String(text).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9 ]/g,' ').replace(/\s+/g,' ').trim();}

function canonical(text){const aliases={vc:'voce',vcs:'voces',c:'com',q:'que',pq:'porque',tb:'tambem',tbm:'tambem',to:'estou',tava:'estava',ta:'esta',n:'nao',num:'nao',pra:'para',pro:'para o',blz:'beleza'};return normalize(text).split(' ').map(w=>Object.hasOwn(aliases,w)?aliases[w]:w).join(' ');}

module.exports={normalize,canonical};
