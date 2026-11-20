"""One JSON object per command. Human interactive chat is implemented by any harness."""
import argparse
import json
import os
import sys
from pathlib import Path
from .store import Store
from .service import Service

def main():
    parser=argparse.ArgumentParser(description='Local model-neutral agentic data engineering workbench')
    parser.add_argument('--home',default=os.getenv('ADE_HOME','.ade'))
    parser.add_argument('--source',default=os.getenv('ADE_SOURCE_ROOT'))
    parser.add_argument('--metadata',default=os.getenv('ADE_METADATA_FILE'))
    sub=parser.add_subparsers(dest='command',required=True)
    call=sub.add_parser('call'); call.add_argument('json',nargs='?',default='-')
    sub.add_parser('demo'); sub.add_parser('catalog')
    serve=sub.add_parser('serve'); serve.add_argument('--port',type=int,default=8765)
    export=sub.add_parser('export'); export.add_argument('project_id'); export.add_argument('directory')
    args=parser.parse_args(); service=Service(Store(args.home),args.source,args.metadata)
    try:
        if args.command=='serve':
            from .server import LocalServer
            server=LocalServer(service,args.port)
            print(json.dumps({'url':server.origin,'session_token':server.token,'note':'Paste token into local UI. Keep it private.'}),flush=True)
            server.serve_forever(); return
        if args.command=='call': result=service.call(json.loads(sys.stdin.read() if args.json=='-' else args.json))
        elif args.command in ('demo','catalog'): result=service.call({'action':args.command})
        else:
            from .export import export_project
            result=export_project(service.store,args.project_id,Path(args.directory))
        print(json.dumps({'ok':True,'result':result},ensure_ascii=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError) as exc:
        print(json.dumps({'ok':False,'error':str(exc)})); raise SystemExit(1)

if __name__=='__main__': main()
