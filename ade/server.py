"""Loopback-only UI with Host/Origin checks and a session bearer/CSRF secret."""
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from .store import ROOT

class LocalServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,service,port=8765,token=None):
        self.service=service; self.token=token or secrets.token_urlsafe(32)
        super().__init__(('127.0.0.1',port),Handler)
        self.origin='http://127.0.0.1:'+str(self.server_port)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,status,value,kind='application/json'):
        data=json.dumps(value).encode() if kind=='application/json' else value
        self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers(); self.wfile.write(data)
    def host_ok(self): return self.headers.get('Host')=='127.0.0.1:'+str(self.server.server_port)
    def authenticated(self): return secrets.compare_digest(self.headers.get('Authorization',''),'Bearer '+self.server.token)
    def do_GET(self):
        if not self.host_ok(): return self.send(403,{'error':'Invalid Host'})
        path=urlparse(self.path).path
        mapping={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
        if path not in mapping: return self.send(404,{'error':'Not found'})
        file,kind=mapping[path]; self.send(200,(ROOT/'web'/file).read_bytes(),kind)
    def do_POST(self):
        if not self.host_ok() or self.headers.get('Origin')!=self.server.origin:
            return self.send(403,{'error':'Invalid Host or Origin'})
        if not self.authenticated() or not secrets.compare_digest(self.headers.get('X-CSRF-Token',''),self.server.token):
            return self.send(403,{'error':'Invalid local session token'})
        if self.path!='/api': return self.send(404,{'error':'Not found'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=1_000_000: return self.send(413,{'error':'Invalid body size'})
            x=json.loads(self.rfile.read(n))
            # Browser is the human interface; worker lease calls are CLI-only.
            if x.get('action') in ('tool','complete','handoff'): return self.send(403,{'error':'Use scoped worker CLI for handoff operations'})
            if x.get('action') in ('run','drive'):
                # Return immediately so browser stays responsive during model calls.
                from .runtime import Provider
                Provider() # fail visibly before starting when not configured
                def work():
                    try: self.server.service.call(x)
                    except Exception as exc:
                        from .store import event
                        try:
                            with self.server.service.store.edit(x['project_id']) as p: event(p,'execution_request_failed',error=str(exc))
                        except Exception: pass
                threading.Thread(target=work,daemon=True).start()
                return self.send(202,{'status':'requested','note':'Refresh job status for the durable result'})
            self.send(200,{'result':self.server.service.call(x)})
        except (ValueError,KeyError,TypeError,OSError) as exc: self.send(400,{'error':str(exc)})
        except Exception: self.send(500,{'error':'Internal error; inspect local logs'})
