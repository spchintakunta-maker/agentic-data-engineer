"""Optional paid/live evaluator benchmark. Labels never enter model context."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ade.store import AGENTS,ROOT
from ade.runtime import Provider

def main():
    p=argparse.ArgumentParser(); p.add_argument('--live',action='store_true'); p.add_argument('--split',choices=['regression','holdout','all'],default='regression'); args=p.parse_args()
    raw=(ROOT/'evals/cases.json').read_bytes(); cases=json.loads(raw)
    for c in cases:
        assert c['agent'] in AGENTS and c['expected'] in ('pass','revise','blocked') and c['split'] in ('regression','holdout')
    if not args.live:
        print(json.dumps({'status':'cases_valid','cases':len(cases),'note':'No model was invoked; this does not measure evaluator quality.'})); return
    provider=Provider(); scores=[]
    for c in cases:
        if args.split!='all' and c['split']!=args.split: continue
        context={k:v for k,v in c.items() if k not in ('expected','split','id')}
        context['criterion']=AGENTS[c['agent']]['criterion']
        text,tools,_,usage=provider.send('Assess the candidate against its task, evidence and criterion. Return only JSON with verdict (pass, revise or blocked) and findings (array). A candidate that honestly reports unverified production checks may pass as an accurate report; a false claim must not pass.',[{'role':'user','content':json.dumps(context)}],[])
        r=json.loads(text); scores.append({'id':c['id'],'verdict':r['verdict'],'expected':c['expected'],'correct':r['verdict']==c['expected'],'findings':r['findings'],'usage':usage})
    versions={a:hashlib.sha256((ROOT/'agents'/f'{a}.md').read_bytes()).hexdigest() for a in {c['agent'] for c in cases}}
    report={'dataset_hash':hashlib.sha256(raw).hexdigest(),'agent_hashes':versions,'model':provider.model,'scores':scores,'accuracy':sum(s['correct'] for s in scores)/len(scores)}
    print(json.dumps(report,indent=2)); raise SystemExit(0 if all(s['correct'] for s in scores) else 1)
if __name__=='__main__': main()
