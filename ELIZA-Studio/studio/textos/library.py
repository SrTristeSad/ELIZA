"""Local text library with explicit review and immutable training runs."""
import json
import os
from pathlib import Path
import tempfile
import uuid
import shutil
import sys
import subprocess
from studio.shared.io import read_json, write_json, sha
from studio.textos.corpus import document, prepare_documents, validate_bundle, MAX_DOCUMENTS, MAX_LIBRARY_BYTES

class Library:
    def __init__(self,root):
        self.root=Path(root).resolve()
        self.folder=self.root/'workspace'
        self.folder.mkdir(parents=True,exist_ok=True)
        self.file=self.folder/'texts.json'
        self.data=read_json(self.file,MAX_LIBRARY_BYTES*2) if self.file.exists() else dict(documents=[],prepared=None)
        self.process=None
        self.log=None
        self.training=None

    def save(self,data):
        raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode('utf-8')
        if len(raw)>MAX_LIBRARY_BYTES*2:raise ValueError('Biblioteca acima do limite.')
        fd,tmp=tempfile.mkstemp(prefix='texts-',dir=self.folder)
        try:
            with os.fdopen(fd,'wb') as f:f.write(raw)
            os.replace(tmp,self.file)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        self.data=data

    def replace(self,docs):
        if len(docs)>MAX_DOCUMENTS or sum(len(d['text'].encode('utf-8')) for d in docs)>MAX_LIBRARY_BYTES:
            raise ValueError('Limite de 1.000 documentos ou 8 MiB de texto.')
        self.save(dict(documents=docs,prepared=None))

    def add(self,body):
        d=document(uuid.uuid4().hex,body.get('title'),body.get('category'),body.get('source'),body.get('text'))
        if any(x['sha256']==d['sha256'] for x in self.data['documents']):raise ValueError('Texto duplicado na biblioteca.')
        self.replace(self.data['documents']+[d])

    def get(self,ident):
        d=next((d for d in self.data['documents'] if d['id']==ident),None)
        if d is None:raise ValueError('Documento não encontrado.')
        return d

    def edit(self,body):
        old=self.get(body.get('id'))
        d=document(old['id'],body.get('title'),body.get('category'),body.get('source'),body.get('text'),body.get('approved') is True)
        if any(x['id']!=d['id'] and x['sha256']==d['sha256'] for x in self.data['documents']):raise ValueError('Texto duplicado.')
        self.replace([d if x['id']==d['id'] else x for x in self.data['documents']])

    def remove(self,ident):
        self.get(ident)
        self.replace([d for d in self.data['documents'] if d['id']!=ident])

    def prepare(self,size,automatic=False):
        docs=self.data['documents']
        if automatic:
            docs=[];seen=set()
            for old in self.data['documents']:
                try:d=document(old['id'],old['title'],old['category'],old['source'],old['text'],True)
                except ValueError as exc:
                    if 'conteúdo útil' in str(exc) or 'vazio ou inválido' in str(exc):continue
                    raise
                if d['sha256'] not in seen:docs.append(d);seen.add(d['sha256'])
        bundle=prepare_documents(docs,size,allow_train_only=automatic)
        validate_bundle(bundle)
        run='text-'+uuid.uuid4().hex
        folder=self.root/'hybrid-output'/run
        folder.mkdir(parents=True,exist_ok=False)
        try:
            write_json(folder/'text-prepared.json',bundle)
            info=dict(run=run,vocabulary=len(bundle['vocabulary']),statistics=bundle['statistics'],evaluation=bundle['evaluation'])
            self.save({**self.data,'documents':docs,'prepared':info})
        except Exception:
            shutil.rmtree(folder,ignore_errors=True);raise

    def training_status(self):
        if self.process is not None:
            code=self.process.poll()
            if code is not None:
                self.training.update(status='completed' if code==0 else 'failed',exit_code=code)
                self.process=None
                self.log.close();self.log=None
        if not self.training:return None
        info=dict(self.training)
        p=self.root/'hybrid-output'/info['run']/'training.log'
        if p.exists():
            with p.open('rb') as f:
                f.seek(max(0,p.stat().st_size-4000));info['log']=f.read().decode('utf-8',errors='replace')
        return info

    def train(self,epochs,hidden,dialogue=None,device='cpu',batch=8,resume=False):
        self.training_status()
        if self.process is not None:raise ValueError('Já existe um treinamento em execução.')
        if type(epochs)!=int or not 1<=epochs<=60 or type(hidden)!=int or hidden not in (64,128,256,448):
            raise ValueError('Configuração inválida.')
        import re
        if not isinstance(device,str) or not re.fullmatch(r'cpu|(?:directml|xpu):\d{1,2}',device) or type(batch)!=int or batch not in (1,2,4,8,16,32):
            raise ValueError('Dispositivo ou lote inválido.')
        info=dialogue if dialogue is not None else self.data['prepared']
        if not info:raise ValueError('Prepare os dados primeiro.')
        from importlib.util import find_spec
        if not find_spec('numpy') or not find_spec('torch'):
            raise ValueError('Instale NumPy e PyTorch CPU conforme STUDIO.md. A preparação não precisa deles.')
        run=info['run'];folder=self.root/'hybrid-output'/run
        kind='dialogue' if dialogue is not None else 'text'
        output=folder/('model' if kind=='dialogue' else 'pretrained')
        if resume and not (output/'last.pt').is_file():raise ValueError('Não existe checkpoint para retomar este pacote.')
        if output.exists() and not resume:raise ValueError('Este pacote já foi usado. Use Retomar ou prepare outra execução.')
        if kind=='dialogue':
            cmd=[sys.executable,'-m','studio.train','train',str(folder/'split.json'),str(output),'--prepared',str(folder/'prepared.json'),'--allow-train-only']
        else:cmd=[sys.executable,'-m','studio.train','pretrain',str(folder/'text-prepared.json'),str(output)]
        cmd+=['--epochs',str(epochs),'--hidden',str(hidden),'--device',device,'--batch',str(batch)]
        if resume:cmd.append('--resume')
        self.log=(folder/'training.log').open('a' if resume else 'w',encoding='utf-8')
        try:
            self.process=subprocess.Popen(cmd,
                cwd=self.root,stdout=self.log,stderr=subprocess.STDOUT,
                env={**os.environ,'PYTHONUTF8':'1','PYTHONUNBUFFERED':'1','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1'})
        except Exception:
            self.log.close();self.log=None;raise
        self.training=dict(run=run,status='running',kind=kind,device=device,batch=batch,output=str(output.relative_to(self.root)))

    def cancel(self):
        self.training_status()
        if self.process is None:return
        self.process.terminate()
        try:self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
        self.training_status()
        self.training['status']='cancelled'

    def close(self):
        if self.process is not None:
            self.process.terminate()
            try:self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
            self.training_status()

    def state(self):
        docs=self.data['documents']
        return dict(documents=[{k:v for k,v in d.items() if k!='text'} for d in docs],
                    total=len(docs),approved=sum(d['reviewed'] for d in docs),words=sum(d['statistics']['words'] for d in docs),
                    prepared=self.data['prepared'],training=self.training_status())
