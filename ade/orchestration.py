"""Durable, evaluated inter-agent handoffs. Scheduling remains sequential."""
import json

from .design_spec import other_design_jobs
from .store import AGENTS, ROOT, STAGES, WORKFLOW, add_job, event, invalidate, require, uid, version

TASK_TEMPLATES = json.loads((ROOT / "config/tasks.json").read_text())

LEADS = {'coordinator-agent', 'discovery-lead-agent', 'development-lead-agent',
         'architect-agent', 'testing-lead-agent'}
PEERS = {('development-lead-agent', 'architect-agent'),
         ('architect-agent', 'development-lead-agent'),
         ('testing-lead-agent', 'development-lead-agent'),
         ('development-lead-agent', 'testing-lead-agent')}


def allowed(source, target):
    return (target in AGENTS and source != target and
            target != 'evaluation-agent' and
            (AGENTS[source]['parent'] == target or
             (source in LEADS and AGENTS[target]['parent'] == source) or
             (source, target) in PEERS))


def request(store, pid, job, target, kind, task, artifact_ids):
    require(kind in ('consultation', 'design_change'), 'Unknown handoff kind')
    require(isinstance(task, str) and 0 < len(task.strip()) <= 8000, 'Bounded task required')
    require(isinstance(artifact_ids, list) and 0 < len(artifact_ids) <= 20 and
            all(isinstance(a, str) for a in artifact_ids), 'Supply 1–20 evidence artifact IDs')
    with store.edit(pid) as p:
        j = next(x for x in p['jobs'] if x['id'] == job['id'])
        require(j['status'] == 'running' and j.get('lease') == job.get('lease') and
                j['input_epoch'] == p['epoch'] and p['status'] == 'active', 'Stale handoff capability')
        if kind == 'design_change':
            require(j['agent'] in ('development-lead-agent', 'architect-agent') and
                    target == 'architect-agent', 'Only development lead or architect may request design revision')
            require(STAGES.index(p['stage']) >= STAGES.index('design'), 'Design has not started')
        else:
            require(allowed(j['agent'], target), 'Handoff route not allowed')
        depth = j.get('handoff_depth', 0)
        require(depth < 4, 'Handoff depth exhausted; escalate to human')
        require(sum(e['type'] == 'handoff_requested' for e in p['events']) < 40,
                'Project handoff budget exhausted; escalate to human')
        refs = [{'artifact_id': a, 'version': version(p, a)['version']} for a in artifact_ids]
        pending = j.setdefault('handoff_requests', [])
        require(len(pending) < 4, 'At most four handoffs per job attempt')
        require(not any(r['kind'] == 'design_change' for r in pending) and
                (kind != 'design_change' or not pending), 'Design revision must be the only handoff')
        r = {'id': uid(), 'source_job': j['id'], 'source_attempt': j.get('attempt_id'), 'source': j['agent'], 'target': target,
             'kind': kind, 'task': task, 'references': refs, 'depth': depth + 1}
        pending.append(r)
        event(p, 'handoff_requested', request=r)
    status = 'pending_completion' if p.get('evaluation_policy') == 'on_request' else 'pending_evaluation'
    return {'handoff_id': r['id'], 'status': status, 'references': refs}


def dispatch(p, subject):
    """Called in the completion transaction only after the requesting job passes."""
    requests = subject.pop('handoff_requests', [])
    waiting = [j for j in p['jobs'] if subject['id'] in j.get('depends_on', [])]
    for r in requests:
        stage = subject['stage']
        dependencies = []
        if r['kind'] == 'design_change':
            stage = 'design'
            # Never carry downstream evaluator jobs across a changed design.
            # A consultation against the old design cannot be resumed after a
            # rebuild. Keep its report and event history for review.
            downstream = [j for j in p['jobs'] if STAGES.index(j['stage']) > STAGES.index(stage)]
            superseded = [j for j in downstream if j.get('subject') or j.get('handoff')]
            archived_ids = {j['id'] for j in superseded}
            # A new design needs a new downstream task plan. Preserve the prior
            # assignments in history and retire any tasks depending on them.
            downstream_ids = {j['id'] for j in downstream}
            while True:
                obsolete = [j for j in downstream if j['id'] not in archived_ids and
                            (j.get('assigned_by_job') in downstream_ids or
                             archived_ids.intersection(j.get('depends_on', [])))]
                if not obsolete:
                    break
                superseded.extend(obsolete)
                archived_ids.update(j['id'] for j in obsolete)
            p.setdefault('archived_jobs', []).extend(superseded)
            p['jobs'] = [j for j in p['jobs'] if j['id'] not in archived_ids]
            unresolved = {c['id'] for review in p['reviews'] for c in review['comments']
                          if c['status'] != 'resolved'}
            for old in superseded:
                feedback = [cid for cid in old['feedback'] if cid in unresolved]
                if feedback:
                    revision = add_job(p, old['agent'], old['stage'], 'Respond to submitted artifact feedback')
                    revision.update(feedback=feedback, artifact=old['artifact'])
            invalidate(p, stage)
            impact = add_job(p, 'change-impact-agent', stage,
                             'Assess proposed architecture change: ' + r['task'])
            impact.update(handoff=r, handoff_depth=r['depth'], priority=True)
            dependencies = [impact['id']]
        target = add_job(p, r['target'], stage, r['task'])
        target.update(handoff=r, handoff_depth=r['depth'], priority=True,
                      depends_on=dependencies)
        if r['kind'] == 'consultation':
            reply = add_job(p, r['source'], stage,
                            'Integrate the response to handoff ' + r['id'] +
                            '. Read the response artifact; do not repeat the request. ' + r['task'])
            reply.update(handoff=r, handoff_depth=r['depth'], priority=True,
                         depends_on=[target['id']], response_job=target['id'])
            for waiter in waiting:
                waiter['depends_on'].append(reply['id'])
        else:
            # Revised design gets independent review and a human gate before rebuilding.
            review = add_job(p, 'architecture-review-agent', stage,
                             'Review revised architecture and impact for handoff ' + r['id'])
            review.update(priority=True, depends_on=[target['id']], handoff=r,
                          handoff_depth=r['depth'])
        if subject.get('during_build') and r['kind']=='consultation':
            target['during_build'] = reply['during_build'] = True
        event(p, 'handoff_dispatched', handoff_id=r['id'], target_job=target['id'], stage=stage)


def ready(p, job):
    statuses = {j['id']: j['status'] for j in p['jobs']}
    return all(statuses.get(dep) == 'complete' for dep in job.get('depends_on', []))


def runnable_jobs(p):
    """During build, allow version-linked testing work and its follow-ups to take a turn."""
    candidates = [j for j in p['jobs'] if j['status'] == 'queued' and
                  (j['stage'] == p['stage'] or
                   (p['stage'] == 'build' and j['stage'] == 'validate' and j.get('during_build')))
                  and ready(p, j) and (not j.get('technical_spec') or
                  all(other['status']=='complete' for other in other_design_jobs(p, j)))]
    def priority(j):
        if j.get('subject'): return 0
        if j.get('during_build'): return 1
        if j.get('priority'): return 2
        return 3 if j['attempts'] else 4
    return sorted(candidates, key=lambda j: (priority(j), j['created_at']))


def publish_for_testing(p, builder, *, selected_check=None):
    if builder['stage'] not in ('build', 'validate') or not builder['agent'].endswith('-builder-agent'):
        return
    # One check covers the final version of each file written in this accepted attempt.
    files = {e['result']['artifact_id']: e['result'] for e in p['events']
             if e['type'] == 'tool_result' and e.get('attempt_id') == builder['attempt_id']
             and e.get('tool') == 'write_workspace'}
    checks = [j for j in p['jobs'] if j['stage'] == 'validate' and
              (j['agent'] == 'testing-lead-agent' or AGENTS[j['agent']]['parent'] == 'testing-lead-agent')
              and builder['id'] in j.get('depends_on', [])]
    if selected_check is not None:
        checks = [selected_check]
    elif files:
        # A repair can be a separate assignment. Repeat each affected check, keeping
        # the previous failed attempt and its handoff available as evidence.
        families = {j.get('validation_family', j['id']) for j in checks}
        for old in list(reversed(p['jobs'])):
            family = old.get('validation_family', old['id'])
            if family in families or not any(ref['artifact_id'] in files
                    for build in old.get('validation_inputs', {}).values() for ref in build['files']):
                continue
            followup = add_job(p, old['agent'], 'validate', old['task'])
            followup.update(validation_family=family, depends_on=[builder['id']])
            for field in ('acceptance', 'task_template'):
                if field in old:
                    followup[field] = old[field]
            checks.append(followup)
            families.add(family)
    if not checks and not files:
        return
    if not checks:
        check = add_job(p, 'testing-lead-agent', 'validate',
                        'Validate the published build files. Report the checks run and their results. '
                        'Send defects with versioned evidence to the development lead.')
        check['depends_on'] = [builder['id']]
        checks = [check]
    for check in checks:
        inputs = check.setdefault('validation_inputs', {})
        previous = inputs.get(builder['id'], {})
        references = {ref['artifact_id']: ref for ref in previous.get('files', [])}
        references.update(files)
        inputs[builder['id']] = {'artifact_id': builder['artifact'], 'version': builder['artifact_version'],
                                  'files': list(references.values())}
        check.update(during_build=True, status='queued' if check['attempts'] < WORKFLOW['max_attempts'] else 'blocked')
        event(p, 'validation_queued', job=check['id'], agent=check['agent'],
              builder_job=builder['id'], inputs=inputs[builder['id']])


def assignment_targets(source):
    if source == 'task-planner-agent':
        return sorted(name for name in AGENTS if name.endswith(('-builder-agent', '-review-agent'))
                      and AGENTS[name]['parent'] == 'development-lead-agent')
    if source not in LEADS:
        return []
    return sorted(name for name, role in AGENTS.items() if (role['parent'] == source or name == source)
                  and name != 'evaluation-agent')


def plan_assignments(p, job, specs, publish=False):
    """Validate a flat plan. Earlier plan keys or existing job IDs can be prerequisites."""
    targets = assignment_targets(job['agent'])
    require(targets and isinstance(specs, list) and 0 < len(specs) <= 40, 'Invalid assignment plan')
    jobs = {j['id']: j for j in p['jobs']}
    prior = {j['plan_key']: j for j in jobs.values() if j.get('assigned_by_job') == job['id']}
    require(len(jobs) + len(specs) <= 2000, 'Project assignment limit reached')
    local = {}
    for spec in specs:
        require(isinstance(spec, dict), 'Expected assignment object')
        key, owner, stage = (spec.get(k) for k in ('key', 'agent', 'stage'))
        require(isinstance(key, str) and 0 < len(key.strip()) <= 80 and key not in local
                and key not in jobs, 'Invalid or duplicate plan key')
        require(owner in targets and stage in STAGES and STAGES.index(stage) >= STAGES.index(job['stage']),
                'Assignment owner or stage is outside your scope')
        if owner.endswith('-builder-agent') or (owner.endswith('-review-agent') and
                                                 AGENTS[owner]['parent']=='development-lead-agent'):
            require(stage in ('build','validate'), 'Schedule implementation after task-plan approval')
        if owner == 'task-planner-agent':
            require(STAGES.index(stage) >= STAGES.index('task-plan'), 'Task planning follows design approval')
        require(all(isinstance(spec.get(k), str) and 0 < len(spec[k].strip()) <= 8000
                    for k in ('task','acceptance')), 'Task and acceptance criterion required')
        deps = spec.get('depends_on', [])
        require(isinstance(deps,list) and all(isinstance(d,str) for d in deps), 'Invalid dependencies')
        if owner == job['agent']:
            require(deps, 'A lead consolidation task must depend on another assignment')
        resolved = []
        for dep in deps:
            prerequisite = local.get(dep) or jobs.get(dep)
            require(prerequisite and STAGES.index(prerequisite['stage']) <= STAGES.index(stage),
                    'Use earlier plan keys or existing jobs in the same or an earlier stage')
            resolved.append(prerequisite['id'])
        existing = prior.get(key)
        template_id = spec.get('template_id')
        if existing:
            require(existing.get('task_template', {}).get('id') == template_id,
                    'Use a fresh plan key for a different template')
            require(existing.get('plan_dependencies', []) == deps, 'Use a fresh plan key for changed dependencies')
            require((existing['agent'], existing['stage'], existing['task'], existing['acceptance']) ==
                    (owner, stage, spec['task'], spec['acceptance']), 'Use a fresh plan key for new work')
            local[key] = existing
            continue
        template = None
        if 'template_id' in spec:
            require(isinstance(template_id, str) and template_id in TASK_TEMPLATES, 'Unknown task template')
            template = TASK_TEMPLATES[template_id]
            require(template['agent'] == owner, 'Task template belongs to a different agent')
        if publish:
            child = add_job(p, owner, stage, spec['task'])
            child.update(plan_key=key, plan_dependencies=deps, acceptance=spec['acceptance'], depends_on=resolved,
                         assigned_by_job=job['id'], assigned_by_attempt=job['attempt_id'])
            if job.get("during_build") and stage == "validate":
                child["during_build"] = True
            if template:
                child['task_template'] = dict(template, id=template_id)
            if stage=='validate' and (owner=='testing-lead-agent' or AGENTS[owner]['parent']=='testing-lead-agent'):
                for dep in resolved:
                    prerequisite = jobs.get(dep)
                    if prerequisite and prerequisite['status']=='complete':
                        publish_for_testing(p, prerequisite, selected_check=child)
            local[key] = child
            event(p, 'work_assigned', job=child['id'], owner=owner, assigned_by=job['agent'],
                  attempt_id=job['attempt_id'], depends_on=resolved)
        else:
            local[key] = {'id': key, 'stage': stage}


def review_target(p, reviewer, finding):
    require(reviewer['agent'].endswith('-review-agent') and isinstance(finding, dict),
            'Only a reviewer may request a builder revision')
    target = next((j for j in p['jobs'] if j['id'] == finding.get('job_id')), None)
    require(target and target['agent'] == reviewer['agent'].replace('-review-agent','-builder-agent')
            and target.get('artifact') and version(p, target['artifact'])['version'] == target['artifact_version']
            and target['stage'] == reviewer['stage'] and target['status'] == 'complete'
            and type(finding.get('version')) is int and finding['version'] == target.get('artifact_version'),
            'Review requires a completed matching builder assignment and its current version')
    require(target['id'] in reviewer.get('depends_on', []), 'Review must depend on the builder assignment')
    require(isinstance(finding.get('reason'), str) and 0 < len(finding['reason'].strip()) <= 8000,
            'Review finding required')
    return target


def dispatch_work(p, job):
    report = job['completion']
    publish_for_testing(p, job)
    if report.get('assignments'):
        plan_assignments(p, job, report['assignments'], publish=True)
    if report.get('request_changes'):
        finding = report['request_changes']
        target = review_target(p, job, finding)
        target['revision_request'] = dict(finding, reviewer_job=job['id'], reviewer_attempt=job['attempt_id'])
        for assignment in (target, job):
            assignment['status'] = 'queued' if assignment['attempts'] < WORKFLOW['max_attempts'] else 'blocked'
        deps = job.setdefault('depends_on', [])
        if target['id'] not in deps:
            deps.append(target['id'])
        event(p, 'builder_revision_requested', target_job=target['id'], review_job=job['id'],
              attempt_id=job['attempt_id'], version=finding['version'], reason=finding['reason'])
