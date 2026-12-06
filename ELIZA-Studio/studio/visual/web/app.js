'use strict';
const $=id=>document.getElementById(id),token=document.querySelector('meta[name=studio-token]').content;
let offset=0,filter='all',busy=false,current=null;
function status(text,kind=''){ $('status').textContent=text;$('status').className=kind; }
async function api(path,body){
 const r=await fetch(path,{headers:{'X-Studio-Token':token,...(body!==undefined?{'Content-Type':'application/json'}:{})},...(body!==undefined?{method:'POST',body:JSON.stringify(body)}:{})});
 const d=await r.json();if(!r.ok)throw Error(d.error||'Falha no Studio.');return d;
}
function tab(name){$('dialogue-metrics').hidden=name==='library';for(const b of document.querySelectorAll('.tab')){b.classList.toggle('active',b.dataset.tab===name);b.setAttribute('aria-current',b.dataset.tab===name?'step':'false');}for(const p of document.querySelectorAll('main>section'))p.hidden=p.id!==name;}
for(const b of document.querySelectorAll('.tab'))b.onclick=()=>tab(b.dataset.tab);
function trainingOptions(){return {device:$('training-device').value,batch:Number($('training-batch').value)};}
$('detect-hardware').onclick=async()=>{try{status('Detectando hardware…');const d=await api('/api/hardware');const sel=$('training-device'),old=sel.value;sel.replaceChildren();for(const r of d.devices){const o=elem('option',r.name+' ('+r.id+')');o.value=r.id;sel.append(o);}if(d.devices.some(r=>r.id===old))sel.value=old;status(d.devices.length>1?'Selecione a GPU integrada pelo nome.':'Nenhuma GPU compatível detectada; instale o backend e confira o driver.','ok');}catch(e){status(e.message,'error');}};
$('stop-training').onclick=async()=>{if(!confirm('Interromper? A última época concluída fica salva.'))return;try{await api('/api/training/cancel',{});await refresh();status('Treinamento interrompido.','ok');}catch(e){status(e.message,'error');}};
function trainingState(t){$('stop-training').disabled=t?.status!=='running';}
function elem(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function button(text,fn){const b=elem('button',text,'secondary');b.type='button';b.onclick=fn;return b;}
function rowField(label,value,max){const wrap=elem('div'),l=elem('label',label),t=elem('textarea');t.value=value;t.rows=2;t.maxLength=max;l.append(t);wrap.append(l);return {wrap,t};}
function update(d){
 current=d;trainingState(d.training);$('total').textContent=d.total;$('approved').textContent=d.approved;$('pending').textContent=d.pending;$('vocab-stat').textContent=d.prepared?.vocabulary??'—';
 $('report').textContent=d.report.input===undefined?'Nenhuma limpeza executada.':('Última limpeza: '+d.report.rejected+' rejeitado(s). '+Object.entries(d.report.reasons||{}).map(([k,v])=>k.replaceAll('_',' ')+': '+v).join(' · '));
 if(d.report.neural_discarded)$('report').textContent+=' · Descartes neurais: '+d.report.neural_discarded;
 if(d.report.whatsapp){$('report').textContent+=' · WhatsApp: '+Object.entries(d.report.whatsapp).map(([k,v])=>k.replaceAll('_',' ')+': '+v).join(' · ');}
 offset=d.offset;$('rows').replaceChildren();$('page').textContent=d.visible_total?(offset+1)+'–'+Math.min(offset+20,d.visible_total)+' de '+d.visible_total:'Nenhum par';$('prev').disabled=offset===0;$('next').disabled=offset+20>=d.visible_total;
 for(const r of d.rows){
   const article=elem('article',undefined,'entry'),head=elem('header'),origin=elem('span',r.source),tag=elem('span',r.reviewed?'Aprovado':'Pendente','tag'+(r.reviewed?' approved':''));
   head.append(origin,tag);const p=rowField('Usuário',r.prompt,500),a=rowField('ELIZA',r.reply,1000),actions=elem('div',undefined,'actions');
   actions.append(button(r.reviewed?'Salvar revisão':'Salvar e aprovar',()=>run('/api/review',{id:r.id,prompt:p.t.value,reply:a.t.value,approve:true},'Par aprovado.')),button('Manter pendente',()=>run('/api/review',{id:r.id,prompt:p.t.value,reply:a.t.value,approve:false},'Par pendente.')),button('Excluir',()=>{if(confirm('Excluir este par da área de trabalho?'))run('/api/remove',{id:r.id},'Par removido.');}));
   article.append(head,p.wrap,a.wrap,actions);$('rows').append(article);
 }
 $('export-prepared').disabled=!d.prepared;$('dialogue-auto').disabled=d.training?.status==='running';$('dialogue-train').disabled=!d.prepared||d.training?.status==='running';const log=$('dialogue-log');log.hidden=!d.training||d.training.kind!=='dialogue';if(!log.hidden)log.textContent=d.training.status+' · '+d.training.run+'\n'+(d.training.log||'');
 const result=$('prepared-result');result.replaceChildren();
 $('training-help').hidden=!d.prepared;
 if(d.prepared){if(d.prepared.evaluation==='train-only')result.append(elem('p','Treino sem avaliação independente.','hint'));if(d.prepared.skipped_long_pairs)result.append(elem('p',d.prepared.skipped_long_pairs+' pares longos foram ignorados, mas permanecem na biblioteca.','hint'));result.append(elem('p','Pacote: '+d.prepared.run),elem('p','Vocabulário: '+d.prepared.vocabulary+' tokens'));const table=elem('table'),thead=elem('thead'),tr=elem('tr');for(const label of ['Conjunto','Pares','Tokens'])tr.append(elem('th',label));thead.append(tr);table.append(thead);const tb=elem('tbody');for(const [k,v] of Object.entries(d.prepared.statistics)){const line=elem('tr');line.append(elem('td',({train:'Treino',validation:'Validação',test:'Teste'})[k]),elem('td',v.pairs),elem('td',v.tokens));tb.append(line);}table.append(tb);result.append(table);const folder='hybrid-output/'+d.prepared.run;$('training-command').textContent='python -m studio.train train '+folder+'/split.json '+folder+'/model --prepared '+folder+'/prepared.json --epochs 10 --hidden 128 --allow-train-only';}
}
async function refresh(){update(await api('/api/state?offset='+offset+'&filter='+filter));}
async function run(path,body,done,after){
 if(busy)return;busy=true;status('Processando…');document.body.setAttribute('aria-busy','true');
 try{const result=await api(path,body);await refresh();status(done,'ok');if(after)after(result);}catch(e){status(e.message,'error');}finally{busy=false;document.body.removeAttribute('aria-busy');}
}
function format(){const f=$('format').value;$('wa-options').hidden=f!=='whatsapp';if(f==='whatsapp'&&$('source').value==='autoral-local')$('source').value='chat-001';$('prompt-wrap').hidden=f!=='single';$('format-help').textContent={single:'Este formato é um par de diálogo. Escreva a pergunta correspondente; máximo de 1.000 caracteres por resposta.',dialogue:'Use duas linhas por par: Usuário: ... e ELIZA: ... . Separe conversas independentes com uma linha em branco.',tsv:'Cada linha contém uma pergunta, TAB e a resposta.',json:'Lista de objetos com prompt e reply. Todos os pares importados precisam de revisão.',jsonl:'Um objeto JSON com prompt e reply por linha.',whatsapp:'Exporte uma conversa individual sem mídia no WhatsApp e selecione o TXT. O importador só usa mensagens próximas (até 30 minutos).'}[f];}
$('format').onchange=format;
$('file').onchange=async()=>{const f=$('file').files[0];if(!f)return;if(f.size>16*1024*1024){status('Arquivo acima de 16 MiB.','error');return;}try{$('text').value=await f.text();$('filename').textContent=f.name;const ext=f.name.split('.').pop().toLowerCase();if(['json','jsonl','tsv'].includes(ext))$('format').value=ext;else if(/^\s*[\u200e\u200f]*\[?\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}[,\s]/m.test($('text').value))$('format').value='whatsapp';else if(/^(usuário|usuario|pergunta|user)\s*:/i.test($('text').value.trim()))$('format').value='dialogue';else if($('text').value.includes('\t'))$('format').value='tsv';else $('format').value='single';format();}catch(e){status(e.message,'error');}};
function clearInput(){$('wa-speaker').value='';$('wa-consent').checked=false;$('text').value='';$('prompt').value='';$('file').value='';$('filename').textContent='TXT, TSV, JSON ou JSONL · até 16 MiB';}
$('import-btn').onclick=()=>{if($('format').value==='whatsapp'){if(!$('wa-consent').checked){status('Confirme a autorização dos participantes.','error');return;}run('/api/whatsapp',{text:$('text').value,speaker:$('wa-speaker').value,source:$('source').value,confirmed:true},'Conversas importadas e pendentes de revisão.',result=>{clearInput();tab('review');});return;}return run('/api/import',{text:$('text').value,prompt:$('prompt').value,format:$('format').value,source:$('source').value},'Importação processada. Revise os pares pendentes.',result=>{if(result.report.rejected){status('Importação com '+result.report.rejected+' rejeição(ões). Confira a revisão. O texto original foi mantido.','error');}else{clearInput();}tab('review');});};
$('clear-input').onclick=clearInput;
$('example').onclick=()=>run('/api/example',{},'Base autoral de exemplo adicionada.',()=>tab('review'));
$('filter').onchange=()=>{if(busy)return;filter=$('filter').value;offset=0;refresh().catch(e=>status(e.message,'error'));};
$('prev').onclick=()=>{if(busy)return;offset=Math.max(0,offset-20);refresh().catch(e=>status(e.message,'error'));};
$('next').onclick=()=>{if(busy)return;offset+=20;refresh().catch(e=>status(e.message,'error'));};
$('approve-all').onclick=()=>{if(confirm('Você revisou TODOS os pares, inclusive outras páginas, confirmou o direito de uso e retirou dados privados?'))run('/api/approve-all',{confirmed:true},'Pares aprovados.');};
$('prepare-btn').onclick=()=>{if(confirm('Confirme a autorização dos participantes e o direito de uso. A rede neural e os filtros não garantem anonimização.'))run('/api/prepare',{vocabulary:Number($('vocabulary').value),automatic:true},'Pacote preparado e salvo localmente.');};
$('dialogue-auto').onclick=async()=>{if(busy||!confirm('Confirmo o direito de uso e a autorização dos participantes. Iniciar preparação e treino no dispositivo escolhido?'))return;busy=true;status('Preparando diálogos…');try{await api('/api/prepare',{vocabulary:Number($('vocabulary').value),automatic:true});await refresh();await api('/api/dialogue/train',{epochs:Number($('dialogue-epochs').value),hidden:Number($('dialogue-hidden').value),...trainingOptions()});await refresh();status('Treinamento iniciado.','ok');}catch(e){status(e.message,'error');}finally{busy=false;}};
$('dialogue-resume').onclick=()=>run('/api/dialogue/train',{epochs:Number($('dialogue-epochs').value),hidden:Number($('dialogue-hidden').value),...trainingOptions(),resume:true},'Retomada iniciada.');
$('dialogue-train').onclick=()=>run('/api/dialogue/train',{epochs:Number($('dialogue-epochs').value),hidden:Number($('dialogue-hidden').value),...trainingOptions()},'Treinamento iniciado.');
setInterval(()=>{if(!busy&&current?.training?.status==='running'&&current.training.kind==='dialogue')refresh().catch(e=>status(e.message,'error'));},2000);
async function download(path,name){try{const r=await fetch(path,{headers:{'X-Studio-Token':token}});if(!r.ok)throw Error((await r.json()).error);const u=URL.createObjectURL(await r.blob()),a=elem('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}catch(e){status(e.message,'error');}}
$('export-approved').onclick=()=>download('/api/export/approved','cleaned.json');
$('export-prepared').onclick=()=>download('/api/export/prepared','eliza-prepared.zip');
$('copy-command').onclick=async()=>{try{await navigator.clipboard.writeText($('training-command').textContent);status('Comando copiado.','ok');}catch(e){status('Selecione e copie o comando manualmente.','error');}};
format();refresh().then(()=>status('Studio local pronto.','ok')).catch(e=>status(e.message,'error'));
