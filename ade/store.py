"""Transactional project state. UI and CLI call the same service methods."""
import copy
import hashlib
import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not (ROOT/'config/workflow.json').exists():
    ROOT = Path(__file__).resolve().parent/'assets'
WORKFLOW = json.loads((ROOT/'config/workflow.json').read_text())
AGENTS = {a['name']: a for a in json.loads((ROOT/'config/agents.json').read_text())}
STAGES = WORKFLOW['stages']

class Conflict(ValueError): pass

def uid(): return secrets.token_hex(8)
def digest(value): return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
def require(condition, message):
    if not condition: raise Conflict(message)

def event(p, kind, **data):
    p['events'].append({'id':uid(),'at':time.time(),'type':kind,**data})

def route(goal):
    g=goal.lower()
    if any(x in g for x in ('yaml','configuration','config file')): return 'config'
    if any(x in g for x in ('bug','fix','duplicate')): return 'bugfix'
    if any(x in g for x in ('analysis','analyze','analyse')): return 'analysis'
    if any(x in g for x in ('prototype','experiment with')): return 'prototype'
    return 'pipeline'

def project_title(goal, title=None):
    if title is not None:
        require(isinstance(title, str) and 0 < len(title.strip()) <= 80,
                'Enter a project title between 1 and 80 characters')
        return ' '.join(title.split())
    first_line = ' '.join(goal.strip().splitlines()[0].split())
    sentence = first_line.split('. ', 1)[0].rstrip('.')
    label = sentence or first_line
    if len(label) <= 65:
        return label
    prefix = label[:64]
    return (prefix.rsplit(' ', 1)[0] if ' ' in prefix else prefix) + '…'

def add_job(p, agent, stage, task='', subject=None):
    require(agent in AGENTS,'Unknown agent')
    j={'id':uid(),'agent':agent,'stage':stage,'task':task or p['goal'],'status':'queued',
       'attempts':0,'subject':subject,'created_at':time.time(),'feedback':[]}
    p['jobs'].append(j)
    return j

def version(p, aid, number=None):
    require(aid in p['artifacts'],'Unknown artifact')
    a=p['artifacts'][aid]
    if number is None: return a['versions'][-1]
    found=next((v for v in a['versions'] if v['version']==number),None)
    require(found is not None,'Unknown artifact version')
    return found

def fingerprint(p, stage):
    i=STAGES.index(stage)
    return digest({aid:a['versions'][-1]['hash'] for aid,a in p['artifacts'].items() if STAGES.index(a['stage'])<=i})

def missing_validation(p):
    """A failed version stays open until a passing check covers its current replacement."""
    required, passed = set(), set()
    for check in p['jobs']:
        for build in check.get('validation_inputs', {}).values():
            refs = build['files'] or [build]
            for ref in refs:
                aid = ref['artifact_id']
                criterion = (aid, check.get('validation_family', check['id']))
                required.add(criterion)
                if (check['status']=='complete' and check.get('completion', {}).get('validation_outcome')=='passed'
                        and ref['version']==version(p, aid)['version']):
                    passed.add(criterion)
    return sorted({aid for aid, _ in required - passed})


def invalidate(p,stage, *, artifact_update=False):
    i=STAGES.index(stage)
    for gate,decision in p['approvals'].items():
        if STAGES.index(gate)>=i: decision['stale']=True
    # Conservative downstream re-execution. A running job's input epoch will invalidate it.
    p['epoch']+=1
    for j in p['jobs']:
        if artifact_update and stage=='build' and j.get('validation_inputs') and j['status']=='complete':
            continue  # Publishing a new builder version requeues its own checks.
        if j.get('subject') and j['status'] == 'complete':
            continue  # Rerunning the subject creates a new evaluator.
        if STAGES.index(j['stage'])>i and j['status'] in ('complete','blocked','failed'):
            j.update(status='queued',attempts=0)
    if STAGES.index(p['stage'])>i: p['stage']=stage
    p['status']='active'

def put_artifact(p, aid, title, body, owner, stage, *, attempt_id=None, repair_stage=None):
    require(owner in AGENTS,'Unknown owner')
    require(stage in STAGES,'Unknown stage')
    require(isinstance(body,str) and 0<len(body)<=250000,'Artifact must contain 1–250000 characters')
    a=p['artifacts'].get(aid)
    if a:
        require(a['owner']==owner and a['stage']==stage,'Artifact ownership or stage mismatch')
        if a['versions'][-1]['body']==body: return a
        invalidate(p,repair_stage or stage,artifact_update=True)
    else:
        a={'id':aid,'title':title,'owner':owner,'stage':stage,'versions':[]}
        p['artifacts'][aid]=a
        # New evidence changes a previously approved stage too.
        if any(STAGES.index(g)>=STAGES.index(stage) and not d['stale'] for g,d in p['approvals'].items()): invalidate(p,stage)
    a['versions'].append({'version':len(a['versions'])+1,'body':body,'hash':digest(body),'at':time.time()})
    event(p,'artifact_written',artifact=aid,version=a['versions'][-1]['version'],owner=owner,attempt_id=attempt_id)
    return a

class Store:
    def __init__(self, home=None):
        root = home or os.getenv('ADE_PROJECTS_ROOT') or os.getenv('ADE_HOME') or '.ade'
        self.home = Path(root).expanduser().resolve()
        self.home.mkdir(parents=True, exist_ok=True)
        self.path=self.home/'state.db'
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, body TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS preferences (id TEXT PRIMARY KEY, body TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS lessons (id TEXT PRIMARY KEY, body TEXT NOT NULL)')
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=10)
        db.execute('PRAGMA journal_mode=WAL')
        try:
            with db: yield db
        finally: db.close()
    @contextmanager
    def edit(self,pid):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT body FROM projects WHERE id=?',(pid,)).fetchone()
            require(row is not None,'Unknown project')
            p=json.loads(row[0]); yield p
            p['updated_at']=time.time()
            db.execute('UPDATE projects SET body=? WHERE id=?',(json.dumps(p),pid))
    def get(self,pid):
        with self.connect() as db:
            r=db.execute('SELECT body FROM projects WHERE id=?',(pid,)).fetchone()
        require(r is not None,'Unknown project'); return json.loads(r[0])
    def list(self):
        with self.connect() as db: rows=db.execute('SELECT body FROM projects').fetchall()
        return sorted([json.loads(r[0]) for r in rows],key=lambda p:p['updated_at'],reverse=True)
    def create(self,goal,profile=None, evaluation_policy='on_request', *, repo=None, title=None, require_e2e=False):
        require(evaluation_policy in ('on_request','always'), 'Unknown evaluation policy')
        require(isinstance(goal,str) and bool(goal.strip()) and len(goal)<10000,'A concise goal is required')
        profile=profile or route(goal); require(profile in WORKFLOW['profiles'],'Unknown profile')
        p={'id':uid(),'goal':goal,'title':project_title(goal,title),'profile':profile,'stage':'requirements','status':'active','epoch':0,
           'created_at':time.time(),'updated_at':time.time(),'artifacts':{},'questions':[],
           'reviews':[],'approvals':{},'jobs':[],'events':[],'lessons':[],'memory':[], 'proposals':[]}
        require(type(require_e2e) is bool, 'Choose whether to require end-to-end coverage')
        if require_e2e:
            p['acceptance'] = {'items': {}, 'exclusions': {}, 'results': {}}
        p['scheduling']='agent_assigned'
        if title is not None:
            p['title_source']='human'
        add_job(p,'coordinator-agent','requirements',goal)
        p['evaluation_policy'] = evaluation_policy
        event(p,'project_created',profile=profile)
        from contextlib import nullcontext
        from .worktrees import new_worktree
        with new_worktree(self.home, p["id"], repo) if repo else nullcontext() as binding:
            if binding:
                p["worktree"] = binding
            with self.connect() as db:
                db.execute('INSERT INTO projects VALUES (?,?)',(p['id'],json.dumps(p)))
        return p
    def rename(self,pid,title):
        require(title is not None, 'Project title is required')
        with self.edit(pid) as p:
            p['title']=project_title(p['goal'],title)
            p['title_source']='human'
            event(p,'project_renamed',title=p['title'],actor='human')
        return p['title']
    def artifact(self,pid,aid,title,body,owner,stage):
        with self.edit(pid) as p: result=put_artifact(p,aid,title,body,owner,stage)
        return result
    def question(self,pid,text,owner='coordinator-agent',options=None,recommended=None,job_id=None,attempt_id=None):
        require(owner in AGENTS,'Unknown owner'); require(isinstance(text,str) and text.strip(),'Question required')
        q={'id':uid(),'text':text,'owner':owner,'options':options or [],'recommended':recommended,'answer':None,'at':time.time()}
        with self.edit(pid) as p:
            if job_id:
                q.update(job_id=job_id, attempt_id=attempt_id)
            p['questions'].append(q); event(p,'question_asked',question=q['id'],owner=owner)
        return q
    def answer(self,pid,qid,answer):
        require(isinstance(answer,str) and answer.strip(),'Answer required')
        with self.edit(pid) as p:
            q=next((q for q in p['questions'] if q['id']==qid),None); require(q,'Unknown question')
            require(q['answer'] is None,'Question already answered; add a new clarification')
            q.update(answer=answer, answered_at=time.time()); event(p,'question_answered',question=qid,attempt_id=q.get('attempt_id'),answer=answer,actor='human')
            p['memory'].append({'kind':'answer','source':qid,'text':answer,'owner':q['owner']})
            for j in p['jobs']:
                if (j['id']==q['job_id'] if q.get('job_id') else j['agent']==q['owner']) and j['status']=='blocked': j['status']='queued'
        return q
    def new_review(self,pid,aid,number):
        with self.edit(pid) as p:
            v=version(p,aid,number)
            require(number==version(p,aid)['version'],'Review must start on the current version')
            r={'id':uid(),'artifact':aid,'version':number,'hash':v['hash'],'status':'draft','comments':[],'decision':None}
            p['reviews'].append(r)
        return r
    def comment(self,pid,rid,start,end,quote,text):
        with self.edit(pid) as p:
            r=next((r for r in p['reviews'] if r['id']==rid),None); require(r,'Unknown review')
            require(r['status']=='draft','Submitted reviews are immutable')
            body=version(p,r['artifact'],r['version'])['body']
            require(isinstance(start,int) and isinstance(end,int) and 0<=start<end<=len(body),'Invalid selection')
            require(body[start:end]==quote,'Selection does not match artifact version')
            require(isinstance(text,str) and text.strip(),'Comment required')
            c={'id':uid(),'start':start,'end':end,'quote':quote,'text':text,'status':'draft','response':None}
            r['comments'].append(c)
        return c
    def submit_review(self,pid,rid,decision,quote):
        require(decision in ('request_changes','questions','approve'),'Unknown review decision')
        require(isinstance(quote,str) and quote.strip(),'Your decision in your own words is required')
        with self.edit(pid) as p:
            r=next((r for r in p['reviews'] if r['id']==rid),None); require(r,'Unknown review')
            require(r['status']=='draft','Review already submitted')
            current=version(p,r['artifact'])
            require(current['hash']==r['hash'] and current['version']==r['version'],'Artifact changed; start a review of the new version')
            if decision=='approve': require(not r['comments'],'Resolve feedback through a revision before approval')
            else: require(bool(r['comments']),'Add at least one comment')
            r.update(status='submitted',decision=decision,human_quote=quote,submitted_at=time.time())
            for c in r['comments']: c['status']='submitted'
            if decision!='approve':
                a=p['artifacts'][r['artifact']]; invalidate(p,a['stage'])
                j=next((j for j in p['jobs'] if j.get('artifact')==a['id'] and j['agent']==a['owner']),None)
                if j is None: j=add_job(p,a['owner'],a['stage'],'Respond to submitted artifact feedback')
                j.update(status='queued',attempts=0)
                j['feedback'] += [c['id'] for c in r['comments']]
                if a['stage']=='design' and a['owner']!='architect-agent':
                    add_job(p,'architect-agent','design','Reconcile cross-section impact of submitted review '+rid)
            event(p,'review_submitted',review=rid,decision=decision,quote=quote,actor='human')
        return r
    def resolve_comment(self,pid,cid):
        with self.edit(pid) as p:
            c=next((c for r in p['reviews'] for c in r['comments'] if c['id']==cid),None)
            require(c,'Unknown comment'); require(c['status']=='addressed','Agent must address feedback before human resolution')
            c['status']='resolved'; event(p,'comment_resolved',comment=cid,actor='human')
        return c
    def approve(self,pid,stage,quote,recommendation_attempts=None):
        from . import design_spec
        from .acceptance import blockers
        from .validation_evidence import require_checks
        require(stage in WORKFLOW['gates'],'Not an approval gate')
        require(isinstance(quote,str) and quote.strip(),'Your exact decision is required')
        with self.edit(pid) as p:
            require(p['stage']==stage,'Only the current gate can be approved')
            require(not any(j['stage']==stage and j['status']!='complete' for j in p['jobs']),'Stage jobs are incomplete')
            coverage_blockers = blockers(p, stage)
            require(not coverage_blockers, ' '.join(coverage_blockers))
            if stage == 'validate':
                require(not missing_validation(p), 'Passing validation evidence required for current build versions')
            if stage in ('validate','release'):
                require_checks(p)
            if stage == 'design':
                if p.get('scheduling') == 'agent_assigned':
                    require(design_spec.architecture_ready(p),
                            'Complete change-impact analysis followed by an architect design')
                spec = design_spec.current(p)
                require(spec, 'Complete the current technical specification before approving Design')
            require(not any(q['answer'] is None for q in p['questions']),'Open questions block approval')
            require(not any(c['status']!='resolved' for r in p['reviews'] if r['status']=='submitted' for c in r['comments']),'Open review comments block approval')
            require(not any(r['status']=='draft' and r['comments'] for r in p['reviews']),'Submit pending draft feedback first')
            decision={'quote':quote,'fingerprint':fingerprint(p,stage),'at':time.time(),'stale':False}
            selected = [] if recommendation_attempts is None else recommendation_attempts
            eligible = {j.get('attempt_id') for j in p['jobs'] if j['stage']==stage and
                        j['agent'] != 'evaluation-agent' and j.get('attempt_id')}
            require(isinstance(selected, list) and all(isinstance(i,str) and i in eligible for i in selected),
                    'Select current recommendations from this stage')
            decision['recommendation_attempts'] = selected
            if stage == 'design':
                decision['technical_spec'] = {'artifact_id': spec['artifact_id'], 'version': spec['version']}
            p['approvals'][stage]=decision; event(p,'gate_approved',stage=stage,**decision,actor='human')
            p['memory'].append({'kind':'decision','source':stage,'text':quote,'fingerprint':decision['fingerprint']})
        return decision
    def advance(self,pid):
        from . import design_spec
        from .acceptance import blockers
        from .validation_evidence import require_checks
        with self.edit(pid) as p:
            require(p['status']!='paused','Project paused')
            stage=p['stage']
            require(not any(j['status']=='running' for j in p['jobs']), 'A task is still running')
            require(all(j['status']=='complete' for j in p['jobs'] if j['stage']==stage),'Stage has unfinished jobs')
            if stage == 'build':
                from .orchestration import runnable_jobs
                require(not any(j.get('during_build') for j in runnable_jobs(p)), 'Run ready validation work first')
            coverage_blockers = blockers(p, stage)
            require(not coverage_blockers, ' '.join(coverage_blockers))
            if stage == 'validate':
                require(not missing_validation(p), 'Current validation evidence required')
            if stage in ('validate','release'):
                require_checks(p)
            if stage in WORKFLOW['gates']:
                d=p['approvals'].get(stage)
                require(d and not d['stale'] and d['fingerprint']==fingerprint(p,stage),'Human approval required')
                if stage == 'design' and d.get('technical_spec'):
                    spec = design_spec.current(p)
                    require(spec and all(spec[key] == value for key, value in d['technical_spec'].items()),
                            'Review and approve the current technical specification')
            if stage==STAGES[-1]:
                require(all(l['status']!='proposed' for l in p['lessons']),'Decide all proposed lessons before closing')
                p['status']='done'
            else:
                p['stage']=STAGES[STAGES.index(stage)+1]
                if p['stage'] == 'retro' and not any(j['stage']=='retro' and j['agent']=='retro-agent' for j in p['jobs']):
                    add_job(p,'retro-agent','retro','Review project feedback, decisions and attempt evidence.')
                if p.get('scheduling')=='agent_assigned' and not any(j['stage']==p['stage'] for j in p['jobs']):
                    add_job(p,'coordinator-agent',p['stage'],'Direct the '+p['stage']+' stage for: '+p['goal'])
            event(p,'stage_advanced',stage=p['stage'],status=p['status'])
        return p
    def queue(self,pid,agent,task):
        with self.edit(pid) as p:
            require(p['status'] not in ('done','paused'),'Project is not active')
            invalidate(p,p['stage']); j=add_job(p,agent,p['stage'],task)
        return j
    def control(self,pid,action):
        require(action in ('pause','resume','recover'),'Unknown control')
        with self.edit(pid) as p:
            if action=='recover':
                require(p['status']=='paused','Pause project before recovering abandoned jobs')
                for j in p['jobs']:
                    if j['status']=='running':
                        if j.get('attempt_id'):
                            p['attempts'][j['attempt_id']].update(status='recovered', finished_at=time.time())
                        j.update(status='queued',lease=None)
                p['epoch']+=1
            else: p['status']='paused' if action=='pause' else 'active'
            event(p,action,actor='human')
        return p
    def propose_lesson(self,pid,text,scope,evidence,counterexample):
        require(isinstance(text,str) and text.strip() and scope and evidence and counterexample,'Lesson requires scope, evidence and counterexample')
        with self.edit(pid) as p:
            l={'id':uid(),'text':text,'scope':scope,'evidence':evidence,'counterexample':counterexample,'status':'proposed','version':1,'source_project':pid}
            p['lessons'].append(l); event(p,'lesson_proposed',lesson=l['id'])
        return l
    def shared_settings(self):
        with self.connect() as db:
            prefs = [json.loads(row[0]) for row in db.execute('SELECT body FROM preferences')]
            projects = [json.loads(row[0]) for row in db.execute('SELECT body FROM projects')]
        return {'preferences': prefs, 'lessons': [l for p in projects for l in p['lessons']],
                'projects': [{'id': p['id'], 'goal': p['goal']} for p in projects],
                'roles': sorted(AGENTS)}

    @staticmethod
    def check_scope(db, scope, project):
        require(isinstance(scope,str) and (scope == 'all' or scope in AGENTS), 'Unknown agent scope')
        if project is not None:
            require(isinstance(project,str) and db.execute('SELECT 1 FROM projects WHERE id=?',
                    (project,)).fetchone(), 'Unknown project scope')

    def save_preference(self, text, scope='all', project=None, enabled=True, pref_id=None, version=None,
                        *, title=None, projects=None, agents=None):
        require(isinstance(text,str) and 0 < len(text.strip()) <= 4000, 'Enter a preference (up to 4000 characters)')
        require(type(enabled) is bool, 'Invalid preference state')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if title is None and projects is None and agents is None:
                self.check_scope(db, scope, project)
                fields = dict(scope=scope, project=project)
            else:
                require(isinstance(title, str) and 0 < len(title.strip()) <= 160, 'Enter a title (up to 160 characters)')
                require(isinstance(projects, list) and isinstance(agents, list), 'Select projects and agents')
                for pid in projects:
                    require(isinstance(pid, str), 'Unknown project scope')
                    self.check_scope(db, 'all', pid)
                for role in agents:
                    require(role != 'all', 'Use an empty agent list for all agents')
                    self.check_scope(db, role, None)
                fields = dict(title=title.strip(), projects=list(dict.fromkeys(projects)),
                              agents=list(dict.fromkeys(agents)))

            if pref_id is not None:
                row = db.execute('SELECT body FROM preferences WHERE id=?', (pref_id,)).fetchone()
                require(row and json.loads(row[0])['version'] == version, 'Preference changed. Reload to edit.')
            pref = dict(id=pref_id or uid(), text=text.strip(), **fields,
                        enabled=enabled, version=(version+1 if pref_id else 1))
            db.execute('INSERT OR REPLACE INTO preferences VALUES (?,?)',(pref['id'],json.dumps(pref)))
        return pref

    def delete_preference(self, pref_id, version):
        require(type(version) is int and version > 0, 'Invalid preference version')
        with self.connect() as db:
            result = db.execute("DELETE FROM preferences WHERE id=? AND json_extract(body,'$.version')=?",
                                (pref_id, version))
            require(result.rowcount == 1, 'Preference changed or was deleted. Reload your preferences.')
        return {'deleted': pref_id}

    def decide_lesson(self,pid,lid,decision,reason,*,revision=None):
        require(decision in ('approve','reject','defer','proposed'), 'Unknown lesson decision')
        require(isinstance(reason,str) and reason.strip(), 'Reason required')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT body FROM projects WHERE id=?',(pid,)).fetchone()
            require(row,'Unknown project')
            p=json.loads(row[0])
            l=next((l for l in p['lessons'] if l['id']==lid),None)
            require(l,'Unknown lesson')
            if revision is None:
                require(l['status']=='proposed' and decision!='proposed','Lesson already decided')
            else:
                require(l['version']==revision['version'], 'Lesson changed. Reload to edit.')
                text=revision['text']
                require(isinstance(text,str) and 0<len(text.strip())<=4000, 'Enter a lesson (up to 4000 characters)')
                self.check_scope(db, revision['scope'], revision.get('project'))
                l.update(text=text.strip(), scope=revision['scope'], project=revision.get('project'))
            l.update(status=decision,reason=reason,decided_at=time.time(),version=l['version']+1)
            if decision=='approve':
                db.execute('INSERT OR REPLACE INTO lessons VALUES (?,?)',(lid,json.dumps(l)))
            else:
                db.execute('DELETE FROM lessons WHERE id=?',(lid,))
            event(p,'lesson_decided',lesson=lid,decision=decision,reason=reason,actor='human',record=l.copy())
            p['updated_at']=time.time()
            db.execute('UPDATE projects SET body=? WHERE id=?',(json.dumps(p),pid))
        return l

    def memory(self,pid,scope):
        p=self.get(pid)
        def applicable(record):
            if 'agents' in record:
                return ((not record['agents'] or scope in record['agents']) and
                        (not record['projects'] or pid in record['projects']))
            return record['scope'] in (scope,'all') and record.get('project') in (None,pid)
        with self.connect() as db:
            lessons=[json.loads(r[0]) for r in db.execute('SELECT body FROM lessons')]
            prefs=[json.loads(r[0]) for r in db.execute('SELECT body FROM preferences')]
        return {'project':p['memory'], 'lessons':[l for l in lessons if applicable(l) and l['status']=='approve'],
                'preferences':[v for v in prefs if applicable(v) and v['enabled']]}

    def change_profile(self,pid,profile,reason):
        require(profile in WORKFLOW['profiles'],'Unknown profile'); require(reason.strip(),'Reason required')
        with self.edit(pid) as p:
            require(not any(j['status']=='running' for j in p['jobs']),'Stop and recover active workers first')
            p.setdefault('archived_jobs',[]).extend(p['jobs']); p['jobs']=[]
            p['profile']=profile; p['stage']='requirements'; p['status']='active'; p['epoch']+=1
            for d in p['approvals'].values(): d['stale']=True
            p['scheduling']='agent_assigned'
            add_job(p,'coordinator-agent','requirements',p['goal'])
            event(p,'profile_changed',profile=profile,reason=reason,actor='human')
        return p

    def derive(self,pid,goal,profile=None,copy_artifacts=False,require_e2e=None):
        from .worktrees import checked_path
        parent=self.get(pid)
        repo = checked_path(parent['worktree']) if parent.get('worktree') else None
        child=self.create(goal,profile or parent['profile'],repo=repo,
                          require_e2e=bool(parent.get('acceptance')) if require_e2e is None else require_e2e)
        with self.edit(child['id']) as p:
            p['lineage']={'parent_project':pid,'mode':'copy' if copy_artifacts else 'reference','at':time.time()}
            if copy_artifacts:
                for i,a in enumerate(parent['artifacts'].values()):
                    copied=put_artifact(p,'inherited-'+str(i),a['title']+' (unapproved inherited reference)',a['versions'][-1]['body'],a['owner'],a['stage'])
                    copied['origin']={'project':pid,'artifact':a['id'],'version':a['versions'][-1]['version']}
            event(p,'project_derived',parent_project=pid,copy_artifacts=copy_artifacts,actor='human')
        return self.get(child['id'])
