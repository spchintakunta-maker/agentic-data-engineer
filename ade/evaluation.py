"""Load the bundled, synthetic evaluator benchmark for human review."""
import hashlib
import json

from .store import AGENTS, ROOT, require


def evaluator_benchmark():
    raw = (ROOT / 'evals' / 'cases.json').read_bytes()
    cases = json.loads(raw)
    require(isinstance(cases, list) and cases, 'Expected a nonempty evaluator dataset')
    seen = set()
    for case in cases:
        require(isinstance(case, dict) and isinstance(case.get('id'), str)
                and case['id'] and case['id'] not in seen
                and case.get('agent') in AGENTS
                and case.get('expected') in ('pass', 'revise', 'blocked')
                and case.get('split') in ('regression', 'holdout')
                and isinstance(case.get('evidence'), dict)
                and all(isinstance(case.get(key), str) and case[key].strip()
                        for key in ('task', 'candidate')),
                'Invalid evaluator benchmark case')
        seen.add(case['id'])
    return {'cases': cases, 'dataset_hash': hashlib.sha256(raw).hexdigest()}
