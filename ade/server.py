"""Loopback-only UI with Host/Origin checks."""
import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from .export import export_archive
from .store import ROOT, event

class LocalServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,service,port=8765):
        self.service=service
        self.running=set()
        self.run_lock=threading.Lock()
        super().__init__(('127.0.0.1',port),Handler)
        self.origin='http://127.0.0.1:'+str(self.server_port)

    def run_in_background(self, request):
        pid = request['project_id']
        project = self.service.store.get(pid)
        with self.run_lock:
            if pid in self.running or any(job['status']=='running' for job in project['jobs']):
                return False
            self.running.add(pid)

        def execute():
            try:
                with self.service.store.edit(pid) as p:
                    event(p,'execution_requested',actor='human')
                self.service.call(request)
            except Exception as exc:
                try:
                    with self.service.store.edit(pid) as p:
                        event(p,'execution_request_failed',error=str(exc))
                except Exception:
                    logging.exception('Could not record the dashboard run failure')
            finally:
                with self.run_lock:
                    self.running.discard(pid)

        try:
            threading.Thread(target=execute,daemon=True).start()
        except Exception:
            with self.run_lock:
                self.running.discard(pid)
            raise
        return True

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,status,value,kind='application/json',attachment=None):
        data=json.dumps(value).encode() if kind=='application/json' else value
        self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
        if attachment:
            self.send_header('Content-Disposition',f'attachment; filename="{attachment}"')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers(); self.wfile.write(data)
    def host_ok(self): return self.headers.get('Host')=='127.0.0.1:'+str(self.server.server_port)
    def do_GET(self):
        if not self.host_ok(): return self.send(403,{'error':'Invalid Host'})
        path=urlparse(self.path).path
        mapping={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
        if path not in mapping: return self.send(404,{'error':'Not found'})
        file,kind=mapping[path]; self.send(200,(ROOT/'web'/file).read_bytes(),kind)
    def do_POST(self):
        if not self.host_ok() or self.headers.get('Origin')!=self.server.origin:
            return self.send(403,{'error':'Invalid Host or Origin'})
        if self.headers.get_content_type() != 'application/json':
            return self.send(415,{'error':'Expected application/json'})
        if self.path!='/api': return self.send(404,{'error':'Not found'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=1_000_000: return self.send(413,{'error':'Invalid body size'})
            x=json.loads(self.rfile.read(n))
            if not isinstance(x,dict): return self.send(400,{'error':'JSON object required'})
            # Browser is the human interface; worker lease calls are CLI-only.
            if x.get('action') in ('tool','complete','handoff'): return self.send(403,{'error':'Use scoped worker CLI for handoff operations'})
            if x.get('action') in ('run','drive'):
                if not self.server.run_in_background(x):
                    return self.send(409,{'error':'Work is already running for this project.'})
                return self.send(202,{'status':'requested'})
            if x.get('action')=='export_archive':
                archive=export_archive(self.server.service.store,x['project_id'])
                return self.send(200,archive,'application/zip',attachment='ade-project.zip')
            result=self.server.service.call(x)
            if isinstance(result,dict):
                for job in result.get('jobs',[]) + result.get('archived_jobs',[]):
                    job.pop('lease',None)
            if x.get('action')=='get':
                with self.server.run_lock:
                    result['dashboard_running']=x.get('project_id') in self.server.running
            self.send(200,{'result':result})
        except (ValueError,KeyError,TypeError,OSError) as exc: self.send(400,{'error':str(exc)})
        except Exception:
            logging.exception('Dashboard request failed')
            self.send(500,{'error':'The ADE server could not complete this request. See its terminal for details.'})
