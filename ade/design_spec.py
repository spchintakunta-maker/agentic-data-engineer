"""The versioned technical specification reviewed at the design gate."""
import re

from .store import add_job, event, require

TITLE = 'Technical specification'
SECTIONS = (
    'Review summary',
    'Requirements and scope',
    'Architecture and change impact',
    'Interfaces and data contracts',
    'Data and control flow',
    'Decisions and tradeoffs',
    'Operations, risks, and open items',
    'Validation plan',
)
GUIDANCE = (
    'Write one technical specification a reviewer and implementer can use on its own. Use the required H2 '
    'headings in order. Open with the proposed design, the decision requested, and any blocker. '
    'State measurable requirements and exclusions. Describe components, ownership, affected producers and consumers, '
    'and integration points. Specify applicable routes, methods, payloads, errors, schemas, keys, grain, permissions, '
    'and configuration. Describe flow, state transitions, guarantees, failure handling and recovery. Record consequential '
    'decisions, alternatives, tradeoffs, and their exact supporting artifact IDs and versions. Cover rollout, rollback, '
    'operational ownership and monitoring as applicable. Name unresolved issues, their impact, and owners where known. '
    'Map the validation plan to acceptance and risk IDs where available, describing the setup, independent expected result, '
    'and pass criteria for each scenario. Label evidence as executed, planned, or blocked. Where a section does not apply, '
    'give the project-specific reason. Use direct, precise prose. Remove generic assurances, repeated background, '
    'promotional language, fabricated details, and chat-style commentary. ADE appends the versioned source index.'
)


def job_for(project):
    return next((job for job in project['jobs'] if job.get('technical_spec')), None)


def other_design_jobs(project, spec):
    return [job for job in project['jobs'] if job['stage'] == 'design' and job is not spec
            and not (spec and job.get('subject') == spec['id'])]


def architecture_ready(project):
    jobs = [job for job in other_design_jobs(project, job_for(project)) if job['status'] == 'complete']
    impacts = [job['finished_at'] for job in jobs if job['agent'] == 'change-impact-agent' and job.get('finished_at')]
    return bool(impacts and any(job['agent'] == 'architect-agent' and job.get('started_at', 0) >= max(impacts)
                                for job in jobs))


def sources(project):
    jobs = project['jobs'] + project.get('archived_jobs', [])
    spec_ids = {job['id'] for job in jobs if job.get('technical_spec')}
    omitted = {job.get('artifact') for job in jobs if job['id'] in spec_ids or job.get('subject') in spec_ids}
    return [{'artifact_id': artifact['id'], 'title': artifact['title'], 'stage': artifact['stage'],
             'owner': artifact['owner'],
             'version': artifact['versions'][-1]['version']}
            for artifact in project['artifacts'].values()
            if artifact['stage'] in ('requirements', 'discover', 'design')
            and artifact['id'] not in omitted and not artifact.get('technical_spec')]


def current(project):
    job = job_for(project)
    if not job or job['status'] != 'complete' or job.get('spec_sources') != sources(project):
        return None
    artifact = project['artifacts'].get(job.get('artifact'))
    if artifact and artifact['versions'][-1]['version'] == job['artifact_version']:
        return {'artifact_id': artifact['id'], 'version': job['artifact_version'], 'sources': job['spec_sources']}
    return None


def needs_job(project):
    if project['stage'] != 'design':
        return False
    gate = project['approvals'].get('design')
    if gate and not gate['stale'] and not gate.get('technical_spec'):
        return False  # Honor a design decision made before technical specifications were required.
    spec = job_for(project)
    return (all(job['status'] == 'complete' for job in other_design_jobs(project, spec))
            and (project.get('scheduling') != 'agent_assigned' or architecture_ready(project))
            and (spec is None or (spec['status'] == 'complete' and current(project) is None)))


def prepare(project):
    if not needs_job(project):
        return
    job = job_for(project)
    if job is None:
        job = add_job(project, 'documentation-writer-agent', 'design', 'Write the technical specification for design approval.')
        job['technical_spec'] = True
    else:
        job.update(status='queued', attempts=0)
    event(project, 'technical_spec_queued', job=job['id'])


def artifact_body(body, refs):
    require(isinstance(body, str), 'Write the technical specification in Markdown')
    sections = {}
    heading = None
    fence = None
    for line in body.splitlines():
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        match = re.match(r'^ {0,3}##\s+(.*?)(?:\s+#+)?\s*$', line)
        if match:
            heading = match[1]
            require(heading not in sections and heading != 'Source artifacts',
                    'Use distinct headings. ADE adds the Source artifacts section.')
            sections[heading] = False
        elif heading and line.strip() and not line.lstrip().startswith('#'):
            sections[heading] = True
    missing = [name for name in SECTIONS if not sections.get(name)]
    require(not missing, 'Technical specification needs content under: ' + ', '.join(missing))
    require(list(name for name in sections if name in SECTIONS) == list(SECTIONS),
            'Use the required technical specification headings in order')
    source_index = '\n'.join(f"- {ref['title']} ({ref['artifact_id']}, v{ref['version']})" for ref in refs)
    return body.rstrip() + '\n\n## Source artifacts\n\n' + (source_index or 'No source artifacts were recorded.') + '\n'
