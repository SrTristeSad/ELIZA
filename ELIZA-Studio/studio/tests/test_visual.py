import json
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
import re
import io
import zipfile
from studio.visual.workspace import Workspace
from studio.visual.server import make_server

class VisualTests(unittest.TestCase):
    def test_workspace_review_persist_prepare(self):
        with tempfile.TemporaryDirectory() as d:
            w=Workspace(d)
            w.import_text('Olá!','single','autoral','Oi')
            w.import_text('Usuário: Como vai?\nELIZA: Tudo certo.\n\nUsuário: Que filme?\nELIZA: Uma comédia.','dialogue','autoral')
            self.assertEqual(w.state()['pending'],3)
            with self.assertRaises(ValueError):w.prepare(300)
            with self.assertRaises(ValueError):w.approve_all(False)
            w.approve_all(True)
            info=w.prepare(300)
            self.assertEqual(sum(x['pairs'] for x in info['statistics'].values()),3)
            w2=Workspace(d)
            self.assertEqual(w2.state()['approved'],3)
            self.assertEqual(w2.state()['prepared']['run'],info['run'])
            r=w2.state()['rows'][0]
            w2.review(r['id'],r['prompt'],'Olá, tudo certo!',True)
            self.assertIsNone(w2.state()['prepared'])
    def test_json_flags_and_invalid_text(self):
        with tempfile.TemporaryDirectory() as d:
            w=Workspace(d)
            w.import_text('[{"prompt":"Oi","reply":"Olá","reviewed":true}]','json','autoral')
            self.assertEqual(w.state()['pending'],1)
            w.import_text('a@b.com','single','autoral','Contato?')
            self.assertEqual(w.state()['report']['rejected'],1)
            self.assertEqual(w.state()['total'],1)
            self.assertNotIn('a@b.com',str(w.data))
    def test_http_auth_and_page(self):
        with tempfile.TemporaryDirectory() as d:
            server=make_server(d,0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            url=f'http://127.0.0.1:{server.server_port}'
            try:
                page=urllib.request.urlopen(url).read().decode()
                token=re.search(r'name="studio-token" content="([^"]+)"',page)[1]
                with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(url+'/api/state')
                self.assertEqual(e.exception.code,403)
                def call(path,body=None):
                    req=urllib.request.Request(url+path,data=json.dumps(body).encode() if body is not None else None,headers={'X-Studio-Token':token,'Content-Type':'application/json'})
                    return urllib.request.urlopen(req)
                for p,a in [('Oi','Olá!'),('Como vai?','Tudo bem.'),('Tchau','Até logo!')]:
                    result=json.load(call('/api/import',dict(text=a,prompt=p,format='single',source='teste')))
                self.assertEqual(result['pending'],3)
                json.load(call('/api/approve-all',dict(confirmed=True)))
                result=json.load(call('/api/prepare',dict(vocabulary=300)))
                self.assertIsNotNone(result['prepared'])
                with zipfile.ZipFile(io.BytesIO(call('/api/export/prepared').read())) as z:
                    self.assertEqual(set(z.namelist()),{'cleaned.json','split.json','prepared.json'})
                self.assertEqual(json.load(call('/api/state'))['total'],3)
            finally:server.shutdown();server.server_close();thread.join()
