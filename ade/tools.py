"""Model tool broker: identity is derived from the job, never supplied by the model."""
import json
import ast
import os
import tempfile
from pathlib import Path
from .store import AGENTS, ROOT, require, uid, event
from .checks import profile, validate, sql_fixture, incremental_suite
from .publish_checks import publication_suite

SCHEMAS={}
def schema(name,description,properties=None,required=None):
    SCHEMAS[name]={'name':name,'description':description,'input_schema':{'type':'object','properties':properties or {},'required':required or [],'additionalProperties':False}}
S={'type':'string'}; A={'type':'array','items':S}
schema('request_handoff','Request technical collaboration with versioned evidence. Finish this job before the target runs. Design changes return to design approval.',{'target':S,'kind':S,'task':S,'artifact_ids':A},['target','kind','task','artifact_ids'])
schema('assign_work','Save assignments with stable keys and dependencies. Include template_id to use a listed task template, or omit it for custom work.',{'assignments':{'type':'array','items':{'type':'object'}}},['assignments'])
schema('get_status','Read project stage, assignment owners, dependencies and status.')
schema('list_agents','List concise agent descriptions and hierarchy; retrieve no skill bodies.')
schema('list_artifacts','List artifact IDs, owners, stages and current versions; not their bodies.')
schema('read_artifact','Read a specific project artifact, optionally at an immutable version.',{'artifact_id':S,'version':{'type':'integer'}},['artifact_id'])
schema('ask_question','Record a consequential question in the coordinator inbox; never answer it on behalf of the human.',{'text':S,'options':A,'recommended':S},['text','options','recommended'])
schema('read_memory','Read project decisions and approved lessons applicable to this agent.')
schema('propose_agents','Propose adding specialists; requires human acceptance and cannot bypass mandatory gates.',{'agents':A,'reason':S},['agents','reason'])
schema('list_source','List bounded permitted text paths in the explicitly configured source root.')
schema('read_source','Read a bounded permitted text file inside the configured source root.',{'path':S},['path'])
schema('read_metadata','Read the approved metadata export, without row data.')
schema('profile_fixture','Profile supplied synthetic rows; do not pass production records.',{'rows':{'type':'array','items':{'type':'object'}}},['rows'])
schema('validate_fixture','Check supplied fixture uniqueness, required fields and references.',{'rows':{'type':'array','items':{'type':'object'}},'keys':A,'required':A,'references':{'type':'object'}},['rows'])
schema('run_sql_fixture','Run a read-only SQLite query against synthetic rows in table fixture, limited to 1000 output rows.',{'sql':S,'rows':{'type':'array','items':{'type':'object'}}},['sql','rows'])
schema('run_incremental_suite','Run real synthetic CDC checks on optional candidate SQLite merge SQL. Default tests bundled reference SQL, not project code.',{'candidate_sql':S})
schema('run_publication_suite','Run the bundled synthetic SQLite example for gated replay, reader visibility, and state recorder failure. This does not execute project code.')
schema('propose_lesson','Propose a reusable lesson with scope and evidence; never promote it.',{'text':S,'scope':S,'evidence':S,'counterexample':S},['text','scope','evidence','counterexample'])
schema('list_workspace','List generated project files; source repository remains unchanged.')
schema('read_workspace','Read a generated project file.',{'path':S},['path'])
schema('write_workspace','Write a generated text file inside the project workspace and preserve its artifact history. No source repository mutation.',{'path':S,'text':S},['path','text'])
schema('check_workspace','Check generated Python syntax and JSON configuration. Does not execute arbitrary generated code.',{'path':S},['path'])

DENIED_PARTS={'.git','.ade','.env','.aws','.ssh','.codex','.claude','node_modules','.venv','__pycache__','evals'}
ALLOWED_SUFFIX={'.md','.py','.sql','.yaml','.yml','.json','.toml','.txt'}

def source_path(root,path):
    require(root is not None,'Source root is not configured')
    root=Path(root).resolve(); rel=Path(path)
    require(not rel.is_absolute() and '..' not in rel.parts,'Path must remain in source root')
    require(not any(p.startswith('.') or p in DENIED_PARTS for p in rel.parts),'Hidden or protected path')
    require(not any(x in rel.name.lower() for x in ('secret','credential','token','private_key')),'Potential credential file is denied')
    target=(root/rel).resolve()
    require(target.is_relative_to(root),'Symlink escapes source root')
    require(not any(p.startswith('.') or p in DENIED_PARTS for p in target.relative_to(root).parts),'Protected target path')
    require(not any(x in target.name.lower() for x in ('secret','credential','token','private_key')),'Potential credential file is denied')
    require(target.is_file() and target.suffix in ALLOWED_SUFFIX,'Only supported text files are readable')
    require(target.stat().st_size<=128000,'Source file exceeds 128 KB')
    return target

class Broker:
    def __init__(self,store,pid,job,source=None,metadata=None):
        self.store=store; self.pid=pid; self.job=job; self.agent=job['agent']; self.source=source; self.metadata=metadata
    def definitions(self): return [SCHEMAS[n] for n in AGENTS[self.agent]['tools']]
    def call(self,name,args):
        require(name in AGENTS[self.agent]['tools'],'Tool not allowed for this agent')
        require(isinstance(args,dict),'Tool arguments must be an object')
        spec=SCHEMAS[name]['input_schema']
        require(set(args)<=set(spec['properties']) and set(spec['required'])<=set(args),'Unexpected or missing tool arguments')
        for k,v in args.items():
            t=spec['properties'][k]['type']; require(isinstance(v,{'string':str,'array':list,'object':dict,'integer':int}[t]),'Invalid argument type: '+k)
        s=self.store; pid=self.pid
        binding = s.get(pid).get("worktree") if name in {
            "list_source", "read_source", "list_workspace", "read_workspace", "write_workspace", "check_workspace"
        } else None
        if binding:
            from .worktrees import checked_path
            self.source = checked_path(binding)
        if name=='request_handoff':
            from .orchestration import request
            result=request(s,pid,self.job,**args)
        elif name=='assign_work':
            from .orchestration import plan_assignments
            with s.edit(pid) as project:
                job = next((j for j in project['jobs'] if j['id']==self.job['id']), None)
                require(job and job['status']=='running' and job.get('lease')==self.job.get('lease')
                        and job['input_epoch']==project['epoch'] and project['status']=='active','Expired assignment')
                require(project.get('evaluation_policy')=='on_request','Submit assignments with the evaluated completion')
                plan_assignments(project, job, args['assignments'], publish=True)
                result = {j['plan_key']:j['id'] for j in project['jobs'] if j.get('assigned_by_job')==job['id']}
        elif name=='get_status':
            project = s.get(pid)
            result = {'stage':project['stage'], 'jobs':[
                {k:j[k] for k in ('id','agent','task','stage','status','depends_on') if k in j}
                for j in project['jobs']]}
        elif name=='list_agents': result=[{'name':a['name'],'parent':a['parent'],'description':a['description']} for a in AGENTS.values()]
        elif name=='list_artifacts': result=[{k:a[k] for k in ('id','title','owner','stage')}|{'version':a['versions'][-1]['version']} for a in s.get(pid)['artifacts'].values()]
        elif name=='read_artifact':
            from .store import version
            result=version(s.get(pid),args['artifact_id'],args.get('version'))
        elif name=='ask_question':
            require(2<=len(args['options'])<=3 and all(isinstance(o,str) for o in args['options']) and args['recommended'] in args['options'],'Questions require 2–3 options and a valid recommendation')
            result=s.question(pid,owner=self.agent,job_id=self.job['id'],attempt_id=self.job.get('attempt_id'),**args)
        elif name=='read_memory':
            result=s.memory(pid,self.agent)
            trace=s.get(pid).get('attempts',{}).get(self.job.get('attempt_id'),{})
            result.update(trace.get('shared_memory',{}))
        elif name in ('list_workspace','read_workspace','write_workspace','check_workspace'):
            from .store import digest, put_artifact
            root=self.source if binding else s.home/'workspaces'/pid
            if name=='list_workspace':
                result=[{'path':a['workspace_path'],'artifact_id':a['id'],'version':a['versions'][-1]['version']} for a in s.get(pid)['artifacts'].values() if a.get('workspace_path')]
            elif name=='write_workspace':
                rel=Path(args['path'])
                require(not rel.is_absolute() and '..' not in rel.parts and rel.parts,'Invalid workspace path')
                require(not any(x.startswith('.') or x in DENIED_PARTS for x in rel.parts),'Protected workspace path')
                require(rel.suffix in ALLOWED_SUFFIX,'Unsupported generated file type')
                require(0<len(args['text'])<=128000,'Generated text must be 1–128000 characters')
                root.mkdir(parents=True,exist_ok=True)
                if binding:
                    require(not any((root / part).is_symlink() for part in (rel, *rel.parents)),
                            'Workspace write through a symlink is denied')
                target=(root/rel).resolve(); require(target.is_relative_to(root.resolve()),'Workspace path escapes root')
                aid='file-'+digest(str(rel))[:20]
                target.parent.mkdir(parents=True,exist_ok=True)
                with s.edit(pid) as p:
                    stage = self.job['stage']
                    original = p['artifacts'].get(aid, {})
                    repair = stage=='validate' and original.get('stage')=='build' and self.agent.endswith('-builder-agent')
                    a=put_artifact(p,aid,str(rel),args['text'],self.agent,'build' if repair else stage,
                                   attempt_id=self.job.get('attempt_id'),repair_stage=stage if repair else None)
                    a['workspace_path']=str(rel)
                    # The running writer knows its own file changes. Other leases become stale.
                    j=next((j for j in p['jobs'] if j['id']==self.job['id']),None)
                    if j: j['input_epoch']=p['epoch']
                    fd,temp=tempfile.mkstemp(dir=target.parent,prefix='ade-write-')
                    try:
                        with os.fdopen(fd,'w') as out: out.write(args['text'])
                        os.replace(temp,target)
                    finally:
                        if os.path.exists(temp): os.unlink(temp)
                result={'path':str(rel),'artifact_id':aid,'version':a['versions'][-1]['version'],'sha256':a['versions'][-1]['hash']}
            else:
                target=source_path(root,args['path']); body=target.read_text()
                aid='file-'+digest(str(Path(args['path'])))[:20]
                a=s.get(pid)['artifacts'].get(aid)
                require(a and a['versions'][-1]['hash']==digest(body),'Workspace file differs from recorded artifact; reconcile before use')
                if name=='read_workspace': result={'path':args['path'],'text':body}
                else:
                    try:
                        if target.suffix=='.py': ast.parse(body)
                        elif target.suffix in ('.json','.yaml','.yml'): json.loads(body)
                        else: raise ValueError('No syntax checker for this file type; use a fixture tool or an explicit external validation environment')
                        result={'status':'passed','scope':'syntax only; not execution','path':args['path']}
                    except (SyntaxError,ValueError) as exc: result={'status':'blocked' if target.suffix not in ('.py','.json','.yaml','.yml') else 'failed','reason':str(exc)}
        elif name=='propose_agents':
            require(all(a in AGENTS for a in args['agents']),'Unknown proposed agent')
            result={'id':uid(),**args,'status':'proposed','owner':self.agent,'stage':self.job['stage']}
            with s.edit(pid) as p: p['proposals'].append(result)
        elif name=='list_source':
            require(self.source is not None,'Source root is not configured'); result=[]
            # Do not traverse hidden or dependency directories.
            for folder,dirs,files in os.walk(self.source,followlinks=False):
                dirs[:]=[d for d in dirs if not d.startswith('.') and d not in DENIED_PARTS]
                for f in files:
                    rel=str(Path(folder,f).relative_to(self.source))
                    try: source_path(self.source,rel); result.append(rel)
                    except ValueError: continue
                    if len(result)>=500: break
                if len(result)>=500: break
        elif name=='read_source': result={'path':args['path'],'text':source_path(self.source,args['path']).read_text()}
        elif name=='read_metadata':
            require(self.metadata is not None,'Metadata export is not configured')
            path=Path(self.metadata); require(path.stat().st_size<=128000,'Metadata export too large')
            raw=json.loads(path.read_text()); require(isinstance(raw,list),'Metadata export must be an array')
            allowed={'name','schema','owner','lineage','description','freshness','source','observed_at'}
            require(all(isinstance(x,dict) and set(x)<=allowed for x in raw),'Metadata export contains unsupported fields, possibly rows')
            result=raw
        elif name=='profile_fixture': result=profile(**args)
        elif name=='validate_fixture': result=validate(**args)
        elif name=='run_sql_fixture': result=sql_fixture(**args)
        elif name=='run_incremental_suite': result=incremental_suite(**args)
        elif name=='run_publication_suite': result=publication_suite()
        elif name=='propose_lesson': result=s.propose_lesson(pid,**args)
        else: raise ValueError('Unknown tool')
        with s.edit(pid) as p:
            event(p,'tool_result',attempt_id=self.job.get('attempt_id'),job=self.job['id'],agent=self.agent,tool=name,arguments=args,result=result)
        return result

if __name__=='__main__':
    (ROOT/'config/tools.json').write_text(json.dumps(list(SCHEMAS.values()),indent=2)+'\n')
