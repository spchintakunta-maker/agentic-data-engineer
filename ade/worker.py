"""Scoped JSON-lines worker bridge."""
import json
import sys
from pathlib import Path
from .runtime import completion, tool_call


def serve_worker(store, packet_path, source=None, metadata=None):
    packet=json.loads(Path(packet_path).read_text())
    if 'result' in packet: packet=packet['result']
    for line in sys.stdin:
        try:
            request=json.loads(line)
            if request['action']=='tool':
                result=tool_call(store,packet['project_id'],packet['job_id'],packet['lease'],request['name'],request.get('arguments',{}),source,metadata)
            elif request['action']=='complete': result=completion(store,packet['project_id'],packet['job_id'],packet['lease'],request['result'])
            else: raise ValueError('Only scoped tool and complete actions are available')
            print(json.dumps({'ok':True,'result':result}),flush=True)
        except Exception as exc: print(json.dumps({'ok':False,'error':str(exc)}),flush=True)
