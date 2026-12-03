"""One JSON object per command. Human interactive chat is implemented by any harness."""
from contextlib import redirect_stdout
import argparse
import json
import os
import sys
from pathlib import Path
from .store import Store
from .service import Service

def main():
    parser=argparse.ArgumentParser(description='Local model-neutral agentic data engineering workbench')
    parser.add_argument('--home',help='Override the ADE projects root directory')
    parser.add_argument('--source',default=os.getenv('ADE_SOURCE_ROOT'))
    parser.add_argument('--metadata',default=os.getenv('ADE_METADATA_FILE'))
    sub=parser.add_subparsers(dest='command',required=True)
    call=sub.add_parser('call'); call.add_argument('json',nargs='?',default='-')
    sub.add_parser('mcp').add_argument('packet')
    sub.add_parser('worker').add_argument('packet')
    sub.add_parser('catalog')
    serve=sub.add_parser('serve'); serve.add_argument('--port',type=int,default=8765)
    export=sub.add_parser('export'); export.add_argument('project_id'); export.add_argument('directory')
    args=parser.parse_args(); service=Service(Store(args.home),args.source,args.metadata)
    try:
        if args.command=='mcp':
            import asyncio
            from .mcp_server import serve
            return asyncio.run(serve(service.store, args.packet, args.source, args.metadata))
        if args.command=='worker':
            from .worker import serve_worker
            return serve_worker(service.store, args.packet, args.source, args.metadata)
        if args.command=='serve':
            from .server import LocalServer
            server=LocalServer(service,args.port)
            print(json.dumps({'url':server.origin}),flush=True)
            server.serve_forever(); return
        if args.command=='call':
            request = json.loads(sys.stdin.read() if args.json=='-' else args.json)
            # Framework progress belongs on stderr. Keep stdout machine-readable.
            with redirect_stdout(sys.stderr):
                result = service.call(request)
        elif args.command=='catalog': result=service.call({'action':args.command})
        else:
            from .export import export_project
            result=export_project(service.store,args.project_id,Path(args.directory))
        print(json.dumps({'ok':True,'result':result},ensure_ascii=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError) as exc:
        print(json.dumps({'ok':False,'error':str(exc)})); raise SystemExit(1)

if __name__=='__main__': main()
