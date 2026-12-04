"""Project-local evidence for one execution of one job."""
from .store import require, uid, version


def decisions(p, attempt_id, items):
    require(isinstance(items, list) and len(items) <= 40, 'Expected up to 40 decisions')
    trace = p.get('attempts', {}).get(attempt_id, {})
    answers = trace.get('answer_ids', [])
    records = []
    for item in items:
        require(isinstance(item, dict) and set(item) <= {'choice', 'reason', 'answer_ids', 'artifacts'},
                'Invalid decision fields')
        require(all(isinstance(item.get(k), str) and item[k].strip() for k in ('choice', 'reason')),
                'Decision needs a choice and reason')
        ids = item.get('answer_ids', [])
        require(isinstance(ids, list) and all(q in answers for q in ids),
                'Cited answer was not supplied in this attempt packet')
        refs = item.get('artifacts', [])
        require(isinstance(refs, list), 'Expected artifact references')
        for ref in refs:
            require(isinstance(ref, dict) and set(ref) == {'artifact_id', 'version'} and
                    isinstance(ref['artifact_id'], str) and type(ref['version']) is int,
                    'Cite an artifact ID and integer version')
            version(p, ref['artifact_id'], ref['version'])
        records.append(dict(item, id=uid()))
    return records


def attempt_record(p, attempt_id):
    trace = p.get('attempts', {}).get(attempt_id)
    require(trace is not None, 'Unknown attempt')
    answers = set(trace.get('answer_ids', []))
    return dict(trace, questions_asked=[q for q in p['questions'] if q.get('attempt_id') == attempt_id],
                answers_supplied=[q for q in p['questions'] if q['id'] in answers],
                tool_events=[{'event_id': e['id'], 'tool': e['tool'], 'type': e['type']}
                             for e in p['events'] if e.get('attempt_id') == attempt_id and
                             e['type'] in ('tool_result', 'tool_failed')],
                approvals=[e for e in p['events'] if e['type'] == 'gate_approved' and
                           attempt_id in e.get('recommendation_attempts', [])])
