"""Transactional project state. UI and CLI call the same service methods."""
import copy
import hashlib
import json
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

def invalidate(p,stage):
    i=STAGES.index(stage)
    for gate,decision in p['approvals'].items():
        if STAGES.index(gate)>=i: decision['stale']=True
    # Conservative downstream re-execution. A running job's input epoch will invalidate it.
    p['epoch']+=1
    for j in p['jobs']:
        if STAGES.index(j['stage'])>i and j['status'] in ('complete','blocked','failed'):
            j.update(status='queued',attempts=0)
    if STAGES.index(p['stage'])>i: p['stage']=stage
    p['status']='active'

def put_artifact(p, aid, title, body, owner, stage):
    require(owner in AGENTS,'Unknown owner')
    require(stage in STAGES,'Unknown stage')
    require(isinstance(body,str) and 0<len(body)<=250000,'Artifact must contain 1–250000 characters')
    a=p['artifacts'].get(aid)
    if a:
        require(a['owner']==owner and a['stage']==stage,'Artifact ownership or stage mismatch')
        if a['versions'][-1]['body']==body: return a
        invalidate(p,stage)
    else:
        a={'id':aid,'title':title,'owner':owner,'stage':stage,'versions':[]}
        p['artifacts'][aid]=a
        # New evidence changes a previously approved stage too.
        if any(STAGES.index(g)>=STAGES.index(stage) and not d['stale'] for g,d in p['approvals'].items()): invalidate(p,stage)
    a['versions'].append({'version':len(a['versions'])+1,'body':body,'hash':digest(body),'at':time.time()})
    event(p,'artifact_written',artifact=aid,version=a['versions'][-1]['version'],owner=owner)
    return a

class Store:
    def __init__(self, home=None):
        self.home=Path(home or '.ade').resolve(); self.home.mkdir(parents=True,exist_ok=True)
        self.path=self.home/'state.db'
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, body TEXT NOT NULL)')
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
    def create(self,goal,profile=None):
        require(isinstance(goal,str) and bool(goal.strip()) and len(goal)<10000,'A concise goal is required')
        profile=profile or route(goal); require(profile in WORKFLOW['profiles'],'Unknown profile')
        p={'id':uid(),'goal':goal,'profile':profile,'stage':'requirements','status':'active','epoch':0,
           'created_at':time.time(),'updated_at':time.time(),'artifacts':{},'questions':[],
           'reviews':[],'approvals':{},'jobs':[],'events':[],'lessons':[],'memory':[], 'proposals':[]}
        for stage in STAGES:
            for agent in WORKFLOW['profiles'][profile][stage]: add_job(p,agent,stage)
        event(p,'project_created',profile=profile)
        with self.connect() as db: db.execute('INSERT INTO projects VALUES (?,?)',(p['id'],json.dumps(p)))
        return p
    def artifact(self,pid,aid,title,body,owner,stage):
        with self.edit(pid) as p: result=put_artifact(p,aid,title,body,owner,stage)
        return result
    def question(self,pid,text,owner='coordinator-agent',options=None,recommended=None):
        require(owner in AGENTS,'Unknown owner'); require(isinstance(text,str) and text.strip(),'Question required')
        q={'id':uid(),'text':text,'owner':owner,'options':options or [],'recommended':recommended,'answer':None,'at':time.time()}
        with self.edit(pid) as p:
            p['questions'].append(q); event(p,'question_asked',question=q['id'],owner=owner)
        return q
    def answer(self,pid,qid,answer):
        require(isinstance(answer,str) and answer.strip(),'Answer required')
        with self.edit(pid) as p:
            q=next((q for q in p['questions'] if q['id']==qid),None); require(q,'Unknown question')
            require(q['answer'] is None,'Question already answered; add a new clarification')
            q['answer']=answer; event(p,'question_answered',question=qid,answer=answer,actor='human')
            p['memory'].append({'kind':'answer','source':qid,'text':answer,'owner':q['owner']})
            for j in p['jobs']:
                if j['agent']==q['owner'] and j['status']=='blocked': j['status']='queued'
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
    def approve(self,pid,stage,quote):
        require(stage in WORKFLOW['gates'],'Not an approval gate')
        require(isinstance(quote,str) and quote.strip(),'Your exact decision is required')
        with self.edit(pid) as p:
            require(p['stage']==stage,'Only the current gate can be approved')
            require(not any(j['stage']==stage and j['status']!='complete' for j in p['jobs']),'Stage jobs are incomplete')
            require(not any(q['answer'] is None for q in p['questions']),'Open questions block approval')
            require(not any(c['status']!='resolved' for r in p['reviews'] if r['status']=='submitted' for c in r['comments']),'Open review comments block approval')
            require(not any(r['status']=='draft' and r['comments'] for r in p['reviews']),'Submit pending draft feedback first')
            decision={'quote':quote,'fingerprint':fingerprint(p,stage),'at':time.time(),'stale':False}
            p['approvals'][stage]=decision; event(p,'gate_approved',stage=stage,**decision,actor='human')
            p['memory'].append({'kind':'decision','source':stage,'text':quote,'fingerprint':decision['fingerprint']})
        return decision
    def advance(self,pid):
        with self.edit(pid) as p:
            require(p['status']!='paused','Project paused')
            stage=p['stage']
            require(all(j['status']=='complete' for j in p['jobs'] if j['stage']==stage),'Stage has unfinished jobs')
            if stage in WORKFLOW['gates']:
                d=p['approvals'].get(stage)
                require(d and not d['stale'] and d['fingerprint']==fingerprint(p,stage),'Human approval required')
            if stage==STAGES[-1]:
                require(all(l['status']!='proposed' for l in p['lessons']),'Decide all proposed lessons before closing')
                p['status']='done'
            else: p['stage']=STAGES[STAGES.index(stage)+1]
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
                    if j['status']=='running': j.update(status='queued',lease=None)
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
    def decide_lesson(self,pid,lid,decision,reason):
        require(decision in ('approve','reject','defer'),'Unknown lesson decision'); require(reason.strip(),'Reason required')
        # One transaction includes both project record and reusable memory.
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT body FROM projects WHERE id=?',(pid,)).fetchone(); require(row,'Unknown project')
            p=json.loads(row[0]); l=next((l for l in p['lessons'] if l['id']==lid),None); require(l,'Unknown lesson')
            require(l['status']=='proposed','Lesson already decided; propose a new version')
            l.update(status=decision,reason=reason,decided_at=time.time())
            if decision=='approve': db.execute('INSERT INTO lessons VALUES (?,?)',(lid,json.dumps(l)))
            event(p,'lesson_decided',lesson=lid,decision=decision,reason=reason,actor='human')
            db.execute('UPDATE projects SET body=? WHERE id=?',(json.dumps(p),pid))
        return l
    def memory(self,pid,scope):
        p=self.get(pid)
        with self.connect() as db: lessons=[json.loads(r[0]) for r in db.execute('SELECT body FROM lessons')]
        return {'project':p['memory'],'lessons':[l for l in lessons if l['scope'] in (scope,'all') and l['status']=='approve']}

    def change_profile(self,pid,profile,reason):
        require(profile in WORKFLOW['profiles'],'Unknown profile'); require(reason.strip(),'Reason required')
        with self.edit(pid) as p:
            require(not any(j['status']=='running' for j in p['jobs']),'Stop and recover active workers first')
            p.setdefault('archived_jobs',[]).extend(p['jobs']); p['jobs']=[]
            p['profile']=profile; p['stage']='requirements'; p['status']='active'; p['epoch']+=1
            for d in p['approvals'].values(): d['stale']=True
            for stage in STAGES:
                for agent in WORKFLOW['profiles'][profile][stage]: add_job(p,agent,stage)
            event(p,'profile_changed',profile=profile,reason=reason,actor='human')
        return p

    def derive(self,pid,goal,profile=None,copy_artifacts=False):
        parent=self.get(pid); child=self.create(goal,profile or parent['profile'])
        with self.edit(child['id']) as p:
            p['lineage']={'parent_project':pid,'mode':'copy' if copy_artifacts else 'reference','at':time.time()}
            if copy_artifacts:
                for i,a in enumerate(parent['artifacts'].values()):
                    copied=put_artifact(p,'inherited-'+str(i),a['title']+' (unapproved inherited reference)',a['versions'][-1]['body'],a['owner'],a['stage'])
                    copied['origin']={'project':pid,'artifact':a['id'],'version':a['versions'][-1]['version']}
            event(p,'project_derived',parent_project=pid,copy_artifacts=copy_artifacts,actor='human')
        return self.get(child['id'])
