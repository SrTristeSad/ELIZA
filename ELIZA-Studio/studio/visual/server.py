"""Local-only HTTP server; no external dependencies."""
import argparse
import json
from pathlib import Path
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
import threading
import webbrowser
import errno
from studio.visual.workspace import Workspace
from studio.textos.library import Library
from studio.shared.io import MAX_BYTES

ROOT=Path(__file__).resolve().parents[2]
WEB=Path(__file__).resolve().parent/'web'

def make_server(root=ROOT, port=7860):
    workspace=Workspace(root)
    library=Library(root)
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def valid_host(self):
            return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
        def send_data(self,status,data,kind='application/json; charset=utf-8',filename=None):
            self.send_response(status)
            self.send_header('Content-Type',kind)
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            if filename:self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
            self.end_headers();self.wfile.write(data)
        def respond(self,status,value):
            self.send_data(status,json.dumps(value,ensure_ascii=False).encode('utf-8'))
        def authenticated(self):
            return self.valid_host() and secrets.compare_digest(self.headers.get('X-Studio-Token',''),token)
        def do_GET(self):
            if not self.valid_host():return self.respond(403,{'error':'Host inválido.'})
            url=urlsplit(self.path)
            if url.path in ('/','/app.js','/texts.js','/style.css'):
                name={'/':'index.html','/app.js':'app.js','/texts.js':'texts.js','/style.css':'style.css'}[url.path]
                kind={'index.html':'text/html; charset=utf-8','app.js':'application/javascript; charset=utf-8','texts.js':'application/javascript; charset=utf-8','style.css':'text/css; charset=utf-8'}[name]
                data=(WEB/name).read_bytes()
                if name=='index.html':data=data.replace(b'__STUDIO_TOKEN__',token.encode('ascii'))
                return self.send_data(200,data,kind)
            if not self.authenticated():return self.respond(403,{'error':'Sessão inválida. Recarregue a página.'})
            try:
                with workspace.lock:
                    if url.path=='/api/hardware':
                        import subprocess
                        try:
                            result=subprocess.run([sys.executable,'-m','studio.train','hardware'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=30)
                            if result.returncode:raise ValueError('PyTorch ou backend indisponível. Consulte STUDIO.md.')
                            return self.respond(200,{'devices':json.loads(result.stdout)})
                        except subprocess.TimeoutExpired:raise ValueError('A detecção de hardware excedeu o limite.')
                    if url.path=='/api/texts':return self.respond(200,library.state())
                    if url.path=='/api/texts/document':
                        q=parse_qs(url.query);return self.respond(200,library.get(q.get('id',[''])[0]))
                    if url.path=='/api/texts/export':
                        info=library.data['prepared']
                        if not info:raise ValueError('Prepare os textos primeiro.')
                        return self.send_data(200,(library.root/'hybrid-output'/info['run']/'text-prepared.json').read_bytes(),filename='text-prepared.json')
                    if url.path=='/api/state':
                        q=parse_qs(url.query);offset=int(q.get('offset',['0'])[0]);f=q.get('filter',['all'])[0]
                        if f not in ('all','approved','pending'):raise ValueError('Filtro inválido.')
                        return self.respond(200,{**workspace.state(offset,f),'training':library.training_status()})
                    if url.path=='/api/export/approved':
                        rows=[r for r in workspace.data['rows'] if r['reviewed']]
                        return self.send_data(200,json.dumps(rows,ensure_ascii=False,indent=2).encode('utf-8'),filename='cleaned.json')
                    if url.path=='/api/export/prepared':
                        info=workspace.data['prepared']
                        if not info:raise ValueError('Prepare os dados primeiro.')
                        import io,zipfile
                        result=io.BytesIO()
                        folder=workspace.root/'hybrid-output'/info['run']
                        with zipfile.ZipFile(result,'w',zipfile.ZIP_DEFLATED) as z:
                            for name in ('cleaned.json','split.json','prepared.json'):z.write(folder/name,name)
                        return self.send_data(200,result.getvalue(),'application/zip','eliza-prepared.zip')
                    return self.respond(404,{'error':'Rota não encontrada.'})
            except (ValueError,OSError) as e:return self.respond(400,{'error':str(e)})
        def do_POST(self):
            if not self.authenticated():return self.respond(403,{'error':'Sessão inválida.'})
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.respond(415,{'error':'Envie JSON.'})
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=MAX_BYTES*2:raise ValueError('Requisição acima do limite.')
                body=json.loads(self.rfile.read(size).decode('utf-8'))
                if not isinstance(body,dict):raise ValueError('Objeto inválido.')
                with workspace.lock:
                    route=self.path
                    if route=='/api/texts/preview':
                        from studio.textos.corpus import clean_with_report
                        cleaned,report=clean_with_report(body.get('text'))
                        return self.respond(200,{'text':cleaned,'report':report})
                    if route.startswith('/api/texts/'):
                        if route=='/api/texts/add':library.add(body)
                        elif route=='/api/texts/edit':library.edit(body)
                        elif route=='/api/texts/remove':library.remove(body.get('id'))
                        elif route=='/api/texts/prepare':library.prepare(body.get('vocabulary'),body.get('automatic') is True)
                        elif route=='/api/texts/train':library.train(body.get('epochs'),body.get('hidden'),device=body.get('device','cpu'),batch=body.get('batch',8),resume=body.get('resume') is True)
                        else:return self.respond(404,{'error':'Rota não encontrada.'})
                        return self.respond(200,library.state())
                    if route=='/api/import':workspace.import_text(body.get('text'),body.get('format'),body.get('source'),body.get('prompt'))
                    elif route=='/api/whatsapp':workspace.import_whatsapp(body)
                    elif route=='/api/example':workspace.example()
                    elif route=='/api/review':workspace.review(body.get('id'),body.get('prompt'),body.get('reply'),body.get('approve'))
                    elif route=='/api/remove':workspace.remove(body.get('id'))
                    elif route=='/api/approve-all':workspace.approve_all(body.get('confirmed'))
                    elif route=='/api/prepare':workspace.prepare(body.get('vocabulary'),body.get('automatic') is True)
                    elif route=='/api/training/cancel':library.cancel()
                    elif route=='/api/dialogue/train':
                        info=workspace.data['prepared']
                        if not info:raise ValueError('Prepare os diálogos primeiro.')
                        library.train(body.get('epochs'),body.get('hidden'),dialogue=info,device=body.get('device','cpu'),batch=body.get('batch',8),resume=body.get('resume') is True)
                    else:return self.respond(404,{'error':'Rota não encontrada.'})
                    return self.respond(200,{**workspace.state(),'training':library.training_status()})
            except (ValueError,OSError,KeyError,TypeError) as e:return self.respond(400,{'error':str(e)})
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    server.workspace=workspace
    server.library=library
    return server

def main():
    p=argparse.ArgumentParser(description='ELIZA Studio Visual');p.add_argument('--port',type=int,default=None);p.add_argument('--no-browser',action='store_true');p.add_argument('--diagnostico',action='store_true');args=p.parse_args()
    for name in ('index.html','app.js','texts.js','style.css'):
        if not (WEB/name).is_file():raise FileNotFoundError(WEB/name)
    if args.diagnostico:
        server=make_server(port=0)
        try:
            print('Diagnostico OK: arquivos, biblioteca, area de trabalho e servidor local.',flush=True)
        finally:server.server_close()
        return 0
    ports=[args.port] if args.port is not None else list(range(7860,7871))
    for port in ports:
        try:
            server=make_server(port=port)
            break
        except OSError as e:
            if args.port is not None or not (e.errno==errno.EADDRINUSE or getattr(e,'winerror',None)==10048):raise
            print(f'Porta {port} ocupada, tentando outra...',flush=True)
    else:
        raise RuntimeError('Portas 7860 a 7870 ocupadas. Use --port 7871.')
    url=f'http://127.0.0.1:{server.server_port}'
    print(f'ELIZA Studio: {url}\nMantenha esta janela aberta. Ctrl+C encerra o servidor.',flush=True)
    def open_browser():
        try:
            if not webbrowser.open(url):print('Abra manualmente: '+url,flush=True)
        except Exception as exc:print('Navegador não abriu: '+str(exc)+' | '+url,flush=True)
    if not args.no_browser:threading.Timer(.4,open_browser).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        with server.workspace.lock:server.library.close()
        server.server_close()
    return 0

if __name__=='__main__':sys.exit(main())
