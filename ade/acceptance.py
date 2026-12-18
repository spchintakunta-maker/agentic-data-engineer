"""Trace project outcomes and risks through planning and end-to-end evidence."""
import json
import re

from .store import AGENTS, STAGES, add_job, digest, event, fingerprint, invalidate, require, uid, version
from .validation_evidence import check_text, check_paths, current_inputs, reopen_validation

REQUIREMENTS_ROLE = 'requirements-agent'
PLAN_ROLE = 'task-planner-agent'


def enable(store, pid):
    with store.edit(pid) as project:
        require(project['stage'] == 'requirements' and project['status'] == 'active',
                'Enable end-to-end coverage during Requirements')
        require(not any(j['status'] == 'running' for j in project['jobs']), 'Wait for the running task to finish')
        if not project.get('acceptance'):
            project['acceptance'] = {'items': {}, 'exclusions': {}, 'results': {}}
            if all(job['status'] == 'complete' for job in project['jobs'] if job['stage'] == 'requirements'):
                reopen_intake(project, 'Define the outcomes and risks for end-to-end coverage.')
            else:
                invalidate(project, 'requirements')
            event(project, 'acceptance_enabled', actor='human')
    return coverage(project)


def reopen_intake(project, reason):
    invalidate(project, 'requirements')
    candidates = [job for job in project['jobs']
                  if job['agent'] == REQUIREMENTS_ROLE and job['stage'] == 'requirements']
    if candidates:
        job = candidates[-1]
        job.update(status='queued', attempts=0, coverage_revision=reason)
    else:
        add_job(project, 'coordinator-agent', 'requirements', reason)


def revise(store, pid, reason):
    reason = check_text(reason, 'why requirements need to change', 1000)
    with store.edit(pid) as project:
        require(project.get('acceptance') and project['status'] == 'active', 'Coverage is unavailable for this project')
        require(not any(j['status'] == 'running' for j in project['jobs']), 'Wait for the running task to finish')
        require(not any(j['status'] == 'evaluating' for j in project['jobs'] if j['stage'] == 'requirements'),
                'Finish the requirements evaluation before reopening intake')
        reopen_intake(project, reason)
        event(project, 'acceptance_intake_reopened', reason=reason, actor='human')
    return coverage(project)


def parse_id(value, prefix):
    require(isinstance(value, str) and re.fullmatch(prefix + r'-[1-9][0-9]{0,5}', value),
            f'Use a stable {prefix}-number ID')
    return value


def entries(value, label):
    require(isinstance(value, list) and len(value) <= 50 and
            all(isinstance(row, dict) for row in value), f'Enter up to 50 {label}')
    return value


def parse_requirements(project, rows):
    items = {}
    for row in entries(rows, 'coverage items'):
        kind = row.get('kind')
        require(kind in ('outcome', 'risk'), 'Coverage items must be outcomes or risks')
        ident = parse_id(row.get('id'), 'OUT' if kind == 'outcome' else 'RISK')
        require(ident not in items, f'Duplicate coverage ID {ident}')
        items[ident] = {'id': ident, 'kind': kind,
                        'description': check_text(row.get('description'), 'an outcome or failure', 1000),
                        'expected': check_text(row.get('expected'), 'the expected behavior', 2000)}
    require({item['kind'] for item in items.values()} == {'outcome', 'risk'},
            'Record at least one expected outcome and one plausible failure or scope concern')
    require(set(project['acceptance']['items']) <= items.keys(),
            'Keep existing coverage IDs. Ask the human to exclude items that leave scope.')
    return items


def parse_plan(project, rows):
    scenarios = {}
    active = set(active_ids(project['acceptance']))
    for row in entries(rows, 'end-to-end scenarios'):
        ident = parse_id(row.get('id'), 'E2E')
        require(ident not in scenarios, f'Duplicate scenario ID {ident}')
        expected = row.get('expected')
        require(isinstance(expected, dict) and expected and expected.keys() <= active,
                'Expected observations must name active outcome or risk IDs')
        require(len(json.dumps(expected, allow_nan=False)) <= 8000,
                'Keep expected observations under 8000 characters per scenario')
        owner = row.get('owner')
        require(isinstance(owner, str) and (owner == 'testing-lead-agent' or
                AGENTS.get(owner, {}).get('parent') == 'testing-lead-agent'),
                'Choose the testing lead or a validation specialist as scenario owner')
        scenarios[ident] = {'id': ident, 'expected': expected, 'owner': owner,
                            'paths': check_paths(row.get('paths')),
                            'initial_state': check_text(row.get('initial_state'), 'the starting state', 1000),
                            'trigger': check_text(row.get('trigger'), 'the actions or failure to replay', 2000),
                            'verifier': check_text(row.get('verifier'), 'the independent source for expected results', 2000),
                            'environment': check_text(row.get('environment'), 'the required environment', 120)}
    return scenarios


def active_ids(state):
    return [ident for ident, item in state['items'].items() if not exclusion(state, item)]


def exclusion(state, item):
    decision = state['exclusions'].get(item['id'])
    return decision if decision and decision['item_hash'] == digest(item) else None


def set_disposition(store, pid, ident, reason, excluded):
    require(type(excluded) is bool, 'Choose whether to exclude this item')
    reason = check_text(reason, 'a scope decision reason', 1000)
    with store.edit(pid) as project:
        require(project['status'] == 'active' and STAGES.index(project['stage']) <= STAGES.index('task-plan'),
                'Scope decisions belong in requirements or planning')
        require(not any(j['status'] == 'running' for j in project['jobs']), 'Wait for the running task to finish')
        state = project.get('acceptance')
        require(state and isinstance(ident, str) and ident in state['items'], 'Unknown coverage ID')
        item = state['items'][ident]
        state['exclusions'][ident] = {'reason': reason, 'item_hash': digest(item)} if excluded else None
        require(any(state['items'][key]['kind'] == 'outcome' for key in active_ids(state)),
                'Keep at least one outcome in scope')
        invalidate(project, 'requirements')
        event(project, 'acceptance_scope_decided', item=ident, excluded=excluded, reason=reason, actor='human')
    return coverage(project)


def contract_fields(project, job):
    if not project.get('acceptance'):
        return {}
    role = job['agent'], job['stage']
    if role == (REQUIREMENTS_ROLE, 'requirements'):
        return {'coverage_items': [{'id': 'OUT-1 or RISK-1', 'kind': 'outcome or risk',
                                    'description': 'measurable outcome or plausible failure',
                                    'expected': 'observable correct behavior'}]}
    if role == (PLAN_ROLE, 'task-plan'):
        return {'coverage_scenarios': [{'id': 'E2E-1', 'initial_state': 'starting data and state',
                                        'trigger': 'ordered actions including failure or recovery where applicable',
                                        'expected': {'OUT-1': 'actual JSON value expected from the verifier'},
                                        'verifier': 'independent oracle and how to observe the result',
                                        'owner': 'validation agent ID', 'environment': 'execution environment',
                                        'paths': ['published/path.sql', 'published/test_or_fixture.py']}]}
    return {}


def normalize_completion(project, job, report):
    fields = contract_fields(project, job)
    for key, parse in [('coverage_items', parse_requirements), ('coverage_scenarios', parse_plan)]:
        require(key not in report or key in fields, 'Only the assigned requirements agent or task planner may submit coverage')
        if key in fields and report['status'] == 'complete' and not report['questions'] and not any(
            q.get('job_id') == job['id'] and q['answer'] is None for q in project['questions']
        ):
            report[key] = list(parse(project, report.get(key)).values())


def accepted(project, job):
    state = project.get('acceptance')
    if not state:
        return
    report = job['completion']
    ref = {'artifact_id': job['artifact'], 'version': job['artifact_version'],
           'job_id': job['id'], 'attempt_id': job['attempt_id']}
    if 'coverage_items' in report:
        items = {item['id']: item for item in report['coverage_items']}
        if state.get('requirements') and items != state['items']:
            invalidate(project, 'requirements')
        state.update(items=items, requirements=ref)
        event(project, 'acceptance_requirements_recorded', source=ref, items=report['coverage_items'])
    if 'coverage_scenarios' in report:
        scenarios = {row['id']: row for row in report['coverage_scenarios']}
        if state.get('plan') and scenarios != state['scenarios']:
            invalidate(project, 'task-plan')
        state.update(scenarios=scenarios, plan=ref, planned_for=planning_basis(project))
        event(project, 'acceptance_plan_recorded', source=ref, scenarios=report['coverage_scenarios'])


def planning_basis(project):
    state = project['acceptance']
    return digest([state.get('requirements'), state['items'], state['exclusions'], fingerprint(project, 'design')])


def current_source(project, ref):
    return bool(ref and any(job['id'] == ref['job_id'] and job['status'] == 'complete'
                            and job.get('attempt_id') == ref['attempt_id']
                            for job in project['jobs']) and
                version(project, ref['artifact_id'])['version'] == ref['version'])


def coverage(project):
    state = project.get('acceptance')
    if not state:
        return None
    requirements_ready = current_source(project, state.get('requirements'))
    plan_ready = (requirements_ready and current_source(project, state.get('plan')) and
                  state.get('planned_for') == planning_basis(project))
    rows = []
    for scenario in state.get('scenarios', {}).values():
        inputs = current_inputs(project, scenario)
        proof = state['results'].get(scenario['id'])
        scope = digest([state['planned_for'], state['plan'], scenario])
        if not plan_ready or (proof and (proof['scope'] != scope or proof['inputs'] != inputs)):
            status = 'stale'
        elif len(inputs) != len(scenario['paths']):
            status = 'waiting_for_files'
        else:
            status = proof['status'] if proof else 'not_run'
        rows.append({**scenario, 'status': status, 'inputs': inputs, 'evidence': proof, 'scope': scope})
    items = [{**item, 'exclusion': exclusion(state, item),
              'scenarios': [row['id'] for row in rows if item['id'] in row['expected']]}
             for item in state['items'].values()]
    return {'requirements': state.get('requirements'), 'plan': state.get('plan'),
            'requirements_ready': requirements_ready, 'plan_ready': plan_ready, 'items': items, 'scenarios': rows}


def agent_context(project):
    matrix = coverage(project)
    for row in matrix['scenarios']:
        row.pop('scope')
        proof = row.pop('evidence')
        if proof:
            row['execution_reference'] = proof['reference']
    return matrix

def blockers(project, stage):
    if stage not in ('requirements', 'design', 'task-plan', 'validate', 'release'):
        return []
    matrix = coverage(project)
    if matrix is None:
        return []
    if not matrix['requirements_ready']:
        return ['Record current outcomes and risks with the requirements agent.']
    if stage in ('requirements', 'design'):
        return []
    if not matrix['plan_ready']:
        return ['Record an end-to-end test plan for the current requirements and design.']
    missing = [item['id'] for item in matrix['items'] if not item['exclusion'] and not item['scenarios']]
    if missing:
        return ['Plan an end-to-end scenario for ' + ', '.join(missing) + '.']
    if stage in ('validate', 'release'):
        outstanding = [row['id'] for row in matrix['scenarios'] if row['status'] != 'passed']
        if outstanding:
            return ['Passing end-to-end evidence required for ' + ', '.join(outstanding) + '.']
    return []


def record(store, pid, ident, scope, inputs, environment, observations, reference, blocked_reason=None):
    reference = check_text(reference, 'an execution report or run reference', 1000)
    with store.edit(pid) as project:
        require(project['status'] in ('active', 'paused') and STAGES.index(project['stage']) >= STAGES.index('build'),
                'Record evidence after task-plan approval and before closing the project')
        require(not any(j['status'] == 'running' for j in project['jobs']), 'Wait for the running task to finish')
        plan = project['approvals'].get('task-plan')
        require(plan and not plan['stale'] and plan['fingerprint'] == fingerprint(project, 'task-plan')
                and not blockers(project, 'task-plan'),
                'Approve the current task plan before recording evidence')
        scenario = next((row for row in coverage(project)['scenarios'] if row['id'] == ident), None)
        require(scenario is not None and scenario['scope'] == scope, 'Scenario changed or is unknown. Refresh the test plan.')
        require(inputs == scenario['inputs'] and len(inputs) == len(scenario['paths']),
                'Published test inputs changed or are missing')
        require(environment == scenario['environment'], 'Evidence must come from the required environment')
        if blocked_reason is not None:
            blocked_reason = check_text(blocked_reason, 'the reason the test could not run', 2000)
            require(observations is None, 'A blocked result cannot include observations')
            checks, status = [], 'blocked'
        else:
            expected = scenario['expected']
            require(isinstance(observations, dict) and observations.keys() == expected.keys() and
                    len(json.dumps(observations, allow_nan=False)) <= 16000, 'Supply an observed JSON value for every covered ID')
            checks = [{'item': key, 'expected': value, 'actual': observations[key],
                       'passed': digest(value) == digest(observations[key])} for key, value in expected.items()]
            status = 'passed' if all(check['passed'] for check in checks) else 'failed'
        evidence = {'id': uid(), 'status': status, 'checks': checks, 'blocked_reason': blocked_reason,
                    'inputs': inputs, 'scope': scope, 'environment': environment, 'reference': reference}
        project['acceptance']['results'][ident] = evidence
        reopen_validation(project)
        event(project, 'acceptance_evidence_recorded', scenario=ident, evidence=evidence, actor='human')
    return evidence
