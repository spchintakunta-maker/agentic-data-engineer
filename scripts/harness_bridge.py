"""Line-oriented scoped worker bridge for any terminal-capable harness.

One JSON request/response per line. Does not expose human actions. An external
harness with unrestricted host access still requires a host-enforced sandbox.
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ade.store import Store
from ade.runtime import completion,tool_call

def main():
    p=argparse.ArgumentParser(); p.add_argument('packet'); p.add_argument('--home',default='.ade'); p.add_argument('--source'); p.add_argument('--metadata'); args=p.parse_args()
    packet=json.loads(Path(args.packet).read_text())
    if 'result' in packet: packet=packet['result']
    store=Store(args.home)
    for line in sys.stdin:
        try:
            request=json.loads(line)
            if request['action']=='tool':
                result=tool_call(store,packet['project_id'],packet['job_id'],packet['lease'],request['name'],request.get('arguments',{}),args.source,args.metadata)
            elif request['action']=='complete': result=completion(store,packet['project_id'],packet['job_id'],packet['lease'],request['result'])
            else: raise ValueError('Only scoped tool and complete actions are available')
            print(json.dumps({'ok':True,'result':result}),flush=True)
        except Exception as exc: print(json.dumps({'ok':False,'error':str(exc)}),flush=True)
if __name__=='__main__': main()
