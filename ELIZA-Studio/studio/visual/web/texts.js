'use strict';
(()=>{
let editing=null,library=null,working=false;
const el=id=>document.getElementById(id);
function clear(){el('lib-clean-report').hidden=true;el('lib-clean-preview').hidden=true;editing=null;el('lib-title').value='';el('lib-source').value='';el('lib-text').value='';el('lib-file').value='';el('lib-filename').textContent='UTF-8 · até 1 MiB por documento';el('lib-save').textContent='Limpar e salvar texto';el('lib-approve').hidden=true;}
function fields(){return {id:editing,title:el('lib-title').value,category:el('lib-category').value,source:el('lib-source').value,text:el('lib-text').value};}
function render(d){
 library=d;trainingState(d.training);el('lib-total').textContent=d.total;el('lib-approved').textContent=d.approved;el('lib-words').textContent=d.words.toLocaleString('pt-BR');
 const list=el('lib-documents');list.replaceChildren();
 if(!d.documents.length)list.append(elem('p','Nenhum documento ainda.'));
 for(const doc of d.documents){
  const item=elem('div',undefined,'lib-doc'),left=elem('div'),actions=elem('div',undefined,'actions');
  left.append(elem('strong',doc.title),elem('div',doc.category+' · '+doc.source,'muted'),elem('div',doc.statistics.words+' palavras · '+doc.statistics.paragraphs+' parágrafos · '+doc.statistics.sentences+' frases estimadas','muted'),elem('span',doc.reviewed?'Aprovado':'Pendente','tag'+(doc.reviewed?' approved':'')));
  if(doc.cleanup){const n=Object.entries(doc.cleanup).filter(([k])=>!k.endsWith('characters')).reduce((s,[,v])=>s+v,0);left.append(elem('div',n+' ocorrências removidas pelos filtros e pela rede neural','muted'));}
  actions.append(button('Revisar',async()=>{if(working)return;try{const r=await api('/api/texts/document?id='+encodeURIComponent(doc.id));editing=r.id;el('lib-clean-report').hidden=true;el('lib-clean-preview').hidden=true;el('lib-title').value=r.title;el('lib-source').value=r.source;el('lib-text').value=r.text;const select=el('lib-category');if(!Array.from(select.options).some(o=>o.value===r.category))select.append(elem('option',r.category));select.value=r.category;el('lib-save').textContent='Salvar revisão pendente';el('lib-approve').hidden=false;el('lib-title').focus();}catch(e){status(e.message,'error');}}),button('Excluir',()=>{if(confirm('Excluir este documento da biblioteca? Pacotes antigos continuam em hybrid-output/.'))mutate('/api/texts/remove',{id:doc.id},'Documento excluído.',()=>{if(editing===doc.id)clear();});}));
  item.append(left,actions);list.append(item);
 }
 el('lib-export').disabled=!d.prepared;el('lib-train').disabled=!d.prepared||d.training?.status==='running';el('lib-auto').disabled=d.training?.status==='running';
 const result=el('lib-result');result.replaceChildren();
 if(d.prepared){
  if(d.prepared.evaluation==='train-only')result.append(elem('p','Treino sem avaliação independente: o corpus não tem três grupos distintos.','hint'));
  result.append(elem('p','Vocabulário: '+d.prepared.vocabulary+' tokens. Pacote '+d.prepared.run,'hint'));
  const table=elem('table'),head=elem('tr');for(const label of ['Conjunto','Obras','Sequências','Tokens'])head.append(elem('th',label));table.append(head);
  for(const [k,v] of Object.entries(d.prepared.statistics)){const tr=elem('tr');for(const val of [({train:'Treino',validation:'Validação',test:'Teste'})[k],v.documents,v.sequences,v.tokens])tr.append(elem('td',val));table.append(tr);}result.append(table);
 }
 const log=el('lib-log');log.hidden=!d.training;
 if(d.training)log.textContent=({running:'Em treinamento',completed:'Concluído',failed:'Falhou',cancelled:'Interrompido'})[d.training.status]+' · '+d.training.run+'\n'+(d.training.log||'')+(d.training.status==='completed'?'\nPesos: '+d.training.output:'');
}
async function refreshLibrary(){render(await api('/api/texts'));}
async function mutate(path,body,msg,after){if(working||busy)return;working=true;status('Processando textos…');try{render(await api(path,body));if(after)after();status(msg,'ok');}catch(e){status(e.message,'error');}finally{working=false;}}
function showCleanup(d){
 const r=d.report,counts=Object.entries(r).filter(([k])=>!k.endsWith('characters'));
 el('lib-clean-report').textContent='Preparação neural + filtros: '+(counts.length?counts.map(([k,v])=>k.replaceAll('_',' ')+': '+v).join(' · '):'nenhum ruído reconhecido')+' · '+r.original_characters+' → '+r.cleaned_characters+' caracteres. Compare com o original antes de salvar.';
 el('lib-clean-report').hidden=false;el('lib-clean-preview').hidden=false;el('lib-cleaned').value=d.text;
}
el('lib-preview').onclick=async()=>{if(working||busy)return;working=true;status('Revisando texto…');try{showCleanup(await api('/api/texts/preview',{text:el('lib-text').value}));status('Prévia pronta. Nenhum texto foi sobrescrito.','ok');}catch(e){status(e.message,'error');}finally{working=false;}};
el('lib-text').addEventListener('input',()=>{el('lib-clean-report').hidden=true;el('lib-clean-preview').hidden=true;});
el('lib-save').onclick=()=>mutate(editing?'/api/texts/edit':'/api/texts/add',{...fields(),approved:false},'Texto salvo para revisão.',clear);
el('lib-approve').onclick=()=>{if(editing&&confirm('Você revisou este texto, tem autorização para usá-lo e retirou dados pessoais?'))mutate('/api/texts/edit',{...fields(),approved:true},'Documento aprovado.',clear);};
el('lib-cancel').onclick=clear;
el('lib-file').onchange=async()=>{const f=el('lib-file').files[0];if(!f)return;if(f.size>1024*1024){status('Arquivo acima de 1 MiB.','error');return;}try{el('lib-text').value=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer());el('lib-filename').textContent=f.name;if(!el('lib-title').value)el('lib-title').value=f.name.replace(/\.[^.]+$/,'');}catch(e){status('Arquivo não está em UTF-8.','error');}};
el('lib-prepare').onclick=()=>{if(confirm('Confirme que você tem direito de uso dos textos. A limpeza automática não garante anonimização.'))mutate('/api/texts/prepare',{vocabulary:Number(el('lib-vocab').value),automatic:true},'Textos preparados automaticamente.');};
el('lib-auto').onclick=async()=>{if(working||busy||!confirm('Confirmo o direito de uso dos textos. O filtro automático não garante anonimização. Treinar agora no dispositivo escolhido?'))return;working=true;status('Preparando textos…');try{if(el('lib-text').value.trim()){if(editing)await api('/api/texts/edit',{...fields(),approved:false});else await api('/api/texts/add',{...fields(),title:el('lib-title').value||'Texto '+new Date().toISOString(),source:el('lib-source').value||'texto-local',approved:false});clear();}render(await api('/api/texts/prepare',{vocabulary:Number(el('lib-vocab').value),automatic:true}));render(await api('/api/texts/train',{epochs:Number(el('lib-epochs').value),hidden:Number(el('lib-hidden').value),...trainingOptions()}));status('Treinamento iniciado.','ok');}catch(e){status(e.message,'error');}finally{working=false;}};
el('lib-export').onclick=()=>download('/api/texts/export','text-prepared.json');
el('lib-resume').onclick=()=>mutate('/api/texts/train',{epochs:Number(el('lib-epochs').value),hidden:Number(el('lib-hidden').value),...trainingOptions(),resume:true},'Retomada iniciada.');
el('lib-train').onclick=()=>{if(confirm('Iniciar pré-treinamento experimental no dispositivo escolhido? Mantenha o terminal aberto.'))mutate('/api/texts/train',{epochs:Number(el('lib-epochs').value),hidden:Number(el('lib-hidden').value),...trainingOptions()},'Pré-treinamento iniciado.');};
refreshLibrary().catch(e=>status(e.message,'error'));
setInterval(()=>{if(!working&&!busy&&library?.training?.status==='running')refreshLibrary().catch(e=>status(e.message,'error'));},2000);
})();
