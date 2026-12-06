"""Persistent local workspace, independent of the Chatbot."""
import copy
import json
import os
from pathlib import Path
import re
import tempfile
import uuid
import threading
from studio.shared.io import MAX_BYTES, MAX_ROWS, read_json, write_json, sha
from studio.importacao.reader import read_rows
from studio.limpeza.cleaner import clean, clean_row
from studio.divisao.splitter import split_rows
from studio.tokenizacao.prepared import tokenize_split

class Workspace:
    def __init__(self, root):
        self.root=Path(root)
        self.dir=self.root/'workspace'
        self.dir.mkdir(parents=True,exist_ok=True)
        self.file=self.dir/'draft.json'
        self.lock=threading.RLock()
        self.data=read_json(self.file,32*1024*1024) if self.file.exists() else dict(rows=[],report={},prepared=None)

    def save(self, data):
        raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode('utf-8')
        if len(raw)>32*1024*1024:raise ValueError('Área de trabalho acima de 32 MiB.')
        fd,temp=tempfile.mkstemp(prefix='draft-',dir=self.dir)
        try:
            with os.fdopen(fd,'wb') as f:f.write(raw)
            os.replace(temp,self.file)
        finally:
            if os.path.exists(temp):os.unlink(temp)
        self.data=data

    def change(self, rows):
        good,pending,report=clean(rows)
        self.save(dict(rows=good+pending,report=report,prepared=None))

    def import_text(self, text, fmt, source, prompt=None):
        if not isinstance(text,str) or not text.strip() or len(text.encode('utf-8'))>MAX_BYTES:
            raise ValueError('Informe texto UTF-8 de até 16 MiB.')
        if not isinstance(source,str) or not source.strip() or len(source)>160:
            raise ValueError('Informe a origem do texto.')
        prefix=uuid.uuid4().hex
        if fmt=='single':
            if not isinstance(prompt,str) or not prompt.strip():raise ValueError('Informe a pergunta correspondente ao texto.')
            incoming=[dict(prompt=prompt,reply=text)]
        elif fmt=='dialogue':
            incoming=[]
            for group,block in enumerate(re.split(r'\n\s*\n',text.strip().replace('\r\n','\n')),1):
                lines=[line.strip() for line in block.splitlines() if line.strip()]
                if len(lines)%2:raise ValueError(f'Conversa {group}: cada fala do usuário precisa de uma resposta.')
                for i in range(0,len(lines),2):
                    p=re.fullmatch(r'(?:usuário|usuario|pergunta|user)\s*:\s*(.+)',lines[i],re.I)
                    a=re.fullmatch(r'(?:eliza|resposta|assistente|assistant)\s*:\s*(.+)',lines[i+1],re.I)
                    if not p or not a:raise ValueError(f'Conversa {group}: use Usuário: ... e ELIZA: ... em linhas separadas.')
                    incoming.append(dict(prompt=p[1],reply=a[1],group=f'dialogue-{prefix}-{group}'))
        elif fmt in ('json','jsonl','tsv'):
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/('input.'+fmt);path.write_text(text,encoding='utf-8')
                incoming=read_rows(path,source)
        else:raise ValueError('Formato não suportado.')
        if not incoming or len(incoming)+len(self.data['rows'])>MAX_ROWS:raise ValueError('Limite de 20.000 pares.')
        rows=[];neural_dropped=0
        for i,r in enumerate(incoming,1):
            if not isinstance(r,dict):
                rows.append(r);continue
            ident=f'{prefix}-{i}'
            row={**r,'id':ident,'source':r.get('source',source),'group':r.get('group',ident),
                 'mode':r.get('mode','normal'),'category':r.get('category','importado'),'reviewed':False}
            if fmt=='tsv':row['group']=ident
            from studio.limpeza.privacy import mask_text
            for field in ('prompt','reply','source','category','group'):
                if isinstance(row.get(field),str):row[field]=mask_text(row[field])[0]
            from studio.limpeza.neural import discard_reason
            if any(discard_reason(row[f]) for f in ('prompt','reply') if isinstance(row.get(f),str)):
                neural_dropped+=1;continue
            rows.append(row)
        self.change(self.data['rows']+rows)
        if neural_dropped:self.save({**self.data,'report':{**self.data['report'],'neural_discarded':neural_dropped}})

    def import_whatsapp(self, body):
        from studio.importacao.whatsapp import import_pairs
        raw=body.get('text')
        if not isinstance(raw,str) or len(raw.encode('utf-8'))>MAX_BYTES:raise ValueError('Limite de 16 MiB por exportação.')
        rows,report=import_pairs(raw,body.get('speaker'),body.get('source'),body.get('confirmed'))
        if len(rows)+len(self.data['rows'])>MAX_ROWS:raise ValueError('Limite de 20.000 pares.')
        self.change(self.data['rows']+rows)
        self.save({**self.data,'report':{**self.data['report'],'whatsapp':report}})

    def example(self):
        seed=read_rows(self.root/'datasets'/'seed.json')
        if len(self.data['rows'])+len(seed)>MAX_ROWS:raise ValueError('Limite de pares excedido.')
        self.change(self.data['rows']+seed)

    def review(self, ident, prompt, reply, approve):
        rows=copy.deepcopy(self.data['rows'])
        row=next((r for r in rows if r['id']==ident),None)
        if row is None:raise ValueError('Par não encontrado.')
        row.update(prompt=prompt,reply=reply,reviewed=approve is True)
        row.update(clean_row(row))
        good,pending,report=clean(rows)
        if report['rejected']:raise ValueError('A edição criaria um par duplicado ou inválido.')
        self.save(dict(rows=good+pending,report=report,prepared=None))

    def remove(self, ident):
        rows=[r for r in self.data['rows'] if r['id']!=ident]
        if len(rows)==len(self.data['rows']):raise ValueError('Par não encontrado.')
        self.change(rows)

    def approve_all(self, confirmed):
        if confirmed is not True:raise ValueError('Confirme a revisão e autorização de uso.')
        self.change([{**r,'reviewed':True} for r in self.data['rows']])

    def prepare(self, size, automatic=False):
        if type(size)!=int or not 261<=size<=1024:raise ValueError('Vocabulário deve ter entre 261 e 1024 tokens.')
        rows=self.data['rows']
        if automatic:
            from studio.limpeza.privacy import mask_text
            from studio.limpeza.neural import discard_reason
            rows=[{**r,'prompt':mask_text(r['prompt'])[0],'reply':mask_text(r['reply'])[0],'reviewed':True} for r in rows if not any(discard_reason(r[f]) for f in ('prompt','reply'))]
            rows,_,_=clean(rows)
        if any(not r['reviewed'] for r in rows):raise ValueError('Revise ou remova os pares pendentes primeiro.')
        split=split_rows(rows,allow_train_only=automatic)
        skipped=0
        if automatic:
            from studio.tokenizacao.bpe import ByteBPE
            from studio.shared.io import MAX_TOKENS
            # Skip oversize pairs rather than truncate sentences or alter intended answers.
            while True:
                vocab=ByteBPE.fit((r[f] for r in split['train'] for f in ('prompt','reply')),size,3)
                valid=[r for r in rows if all(0<len(vocab.encode(r[f]))<=MAX_TOKENS for f in ('prompt','reply'))]
                if len(valid)==len(rows):break
                skipped+=len(rows)-len(valid);rows=valid
                if not rows:raise ValueError('Nenhum par cabe em 160 tokens por campo. Use a biblioteca para textos longos.')
                split=split_rows(rows,allow_train_only=True)
        name='visual-'+uuid.uuid4().hex
        folder=self.root/'hybrid-output'/name
        folder.mkdir(parents=True,exist_ok=False)
        try:
            write_json(folder/'cleaned.json',rows)
            write_json(folder/'split.json',split)
            bundle=tokenize_split(split,sha(folder/'split.json'),size,allow_train_only=automatic)
            write_json(folder/'prepared.json',bundle)
            info=dict(run=name,vocabulary=len(bundle['vocabulary']),statistics=bundle['statistics'],evaluation=bundle['evaluation'],skipped_long_pairs=skipped)
            self.save({**self.data,'rows':self.data['rows'] if automatic else rows,'prepared':info})
        except Exception:
            import shutil
            shutil.rmtree(folder,ignore_errors=True)
            raise
        return info

    def state(self, offset=0, filter='all'):
        rows=self.data['rows']
        selected=[r for r in rows if filter=='all' or r['reviewed']==(filter=='approved')]
        offset=max(0,min(offset,max(0,((len(selected)-1)//20)*20)))
        return dict(rows=selected[offset:offset+20],total=len(rows),visible_total=len(selected),offset=offset,
                    approved=sum(r['reviewed'] for r in rows),pending=sum(not r['reviewed'] for r in rows),
                    report=self.data['report'],prepared=self.data['prepared'])
