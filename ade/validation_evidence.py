"""Human-defined validation requirements and versioned evidence for approval."""
from pathlib import PurePosixPath

from .store import STAGES, event, require, uid, version

CHECK_KINDS = {
    'sequence': 'Replay across runs',
    'reader_visibility': 'Consumer-visible state during a write',
    'write_path': 'Write-path execution',
    'reconciliation': 'State and output reconciliation',
    'cold_review': 'Fresh-context review',
    'automated_review': 'Automated repository review',
}


def check_text(value, label, limit):
    require(isinstance(value, str) and 0 < len(value.strip()) <= limit,
            f'Enter {label} (up to {limit} characters)')
    return value.strip()


def check_paths(paths):
    require(isinstance(paths, list) and 1 <= len(paths) <= 20, 'Supply 1–20 workspace paths')
    paths = [check_text(path, 'a workspace path', 300) for path in paths]
    require(len(set(paths)) == len(paths) and all(
        not PurePosixPath(path).is_absolute() and '..' not in PurePosixPath(path).parts
        and PurePosixPath(path).as_posix() == path and path != '.'
        for path in paths), 'Use distinct relative workspace paths')
    return paths


def add_requirement(store, pid, kind, paths, scenario, expected, environment):
    require(isinstance(kind, str) and kind in CHECK_KINDS, 'Unknown check type')
    requirement = {'id': uid(), 'kind': kind, 'paths': check_paths(paths),
                   'scenario': check_text(scenario, 'a scenario', 1000),
                   'expected': check_text(expected, 'the expected behavior', 2000),
                   'environment': check_text(environment, 'the required environment', 120)}
    with store.edit(pid) as project:
        require(project['status'] != 'done', 'Project is complete')
        require(not any(job['status']=='running' for job in project['jobs']), 'Wait for the running task to finish')
        project.setdefault('required_checks', {})[requirement['id']] = requirement
        reopen_validation(project)
        event(project, 'required_check_added', check=requirement, actor='human')
    return requirement


def current_inputs(project, requirement):
    artifacts = {a['workspace_path']: a for a in project['artifacts'].values() if a.get('workspace_path')}
    return [{'artifact_id': artifacts[path]['id'], 'path': path,
             **{key: version(project, artifacts[path]['id'])[key] for key in ('version','hash')}}
            for path in requirement['paths'] if path in artifacts]


def check_status(project):
    checks = []
    for requirement in project.get('required_checks', {}).values():
        if requirement.get('withdrawn'):
            continue
        inputs = current_inputs(project, requirement)
        evidence = requirement.get('evidence')
        if len(inputs) != len(requirement['paths']):
            status = 'waiting_for_files'
        elif evidence is None:
            status = 'not_run'
        elif evidence['inputs'] != inputs:
            status = 'stale'
        else:
            status = evidence['status']
        checks.append({**requirement, 'inputs': inputs, 'status': status})
    return checks


def require_checks(project):
    blocking = [CHECK_KINDS[check['kind']] + ' (' + check['scenario'][:80] + ')'
                for check in check_status(project) if check['status'] != 'passed']
    require(not blocking, 'Required validation evidence is missing: ' + ', '.join(blocking))


def reopen_validation(project):
    if STAGES.index(project['stage']) > STAGES.index('validate'):
        project['stage'] = 'validate'
    for stage in ('validate', 'release'):
        if stage in project['approvals']:
            project['approvals'][stage]['stale'] = True


def record_evidence(store, pid, check_id, inputs, status, environment, observed, reference):
    require(status in ('passed', 'failed', 'blocked'), 'Unknown check result')
    proof = {'status': status, 'environment': check_text(environment, 'the execution environment', 120),
             'observed': check_text(observed, 'what happened', 4000),
             'reference': check_text(reference, 'an evidence reference', 1000), 'inputs': inputs}
    with store.edit(pid) as project:
        require(project['status'] != 'done', 'Project is complete')
        require(not any(job['status']=='running' for job in project['jobs']), 'Wait for the running task to finish')
        check = project.get('required_checks', {}).get(check_id)
        require(check is not None and not check.get('withdrawn'), 'Unknown active required check')
        pinned = current_inputs(project, check)
        require(len(pinned) == len(check['paths']) and inputs == pinned,
                'Published files changed or are missing. Refresh and use evidence for the current versions.')
        require(proof['environment'] == check['environment'], 'Evidence must come from the required environment')
        check['evidence'] = proof
        reopen_validation(project)
        event(project, 'required_check_recorded', check_id=check_id, evidence=proof, actor='human')
    return proof


def withdraw_requirement(store, pid, check_id, reason):
    reason = check_text(reason, 'a withdrawal reason', 1000)
    with store.edit(pid) as project:
        require(project['status'] != 'done', 'Project is complete')
        require(not any(job['status']=='running' for job in project['jobs']), 'Wait for the running task to finish')
        requirement = project.get('required_checks', {}).get(check_id)
        require(requirement is not None and not requirement.get('withdrawn'), 'Unknown active required check')
        requirement['withdrawn'] = reason
        reopen_validation(project)
        event(project, 'required_check_withdrawn', check_id=check_id, reason=reason, actor='human')
    return requirement
