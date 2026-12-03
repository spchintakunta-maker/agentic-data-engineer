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
from ade.worker import serve_worker

def main():
    p=argparse.ArgumentParser(); p.add_argument('packet'); p.add_argument('--home',help='Override the ADE projects root directory'); p.add_argument('--source'); p.add_argument('--metadata'); args=p.parse_args()
    serve_worker(Store(args.home), args.packet, args.source, args.metadata)
if __name__=='__main__': main()
