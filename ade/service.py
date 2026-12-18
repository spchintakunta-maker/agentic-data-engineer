"""One command boundary shared by human CLI and local HTTP UI."""
from pathlib import Path
from shlex import join

from . import acceptance, design_spec
from .store import Store, AGENTS, WORKFLOW, missing_validation, add_job, event, require, uid, project_title
from .orchestration import runnable_jobs
from .runtime import claim, packet, completion, tool_call, run_next, drive
from .worktrees import repo_root
from .trace import attempt_record
from .evaluation import evaluator_benchmark
from .validation_evidence import CHECK_KINDS, add_requirement, check_status, record_evidence, withdraw_requirement

class Service:
    def __init__(self,store,source=None,metadata=None): self.store=store; self.source=source; self.metadata=metadata
    def call(self,x):
        require(isinstance(x,dict),'JSON object required'); action=x.get('action'); s=self.store; pid=x.get('project_id')
        if action=='list': return [{'id':p['id'],'goal':p['goal'],'title':p.get('title') or project_title(p['goal']),'worktree':p.get('worktree'),'stage':p['stage'],'status':p['status'],'profile':p['profile'],'updated_at':p['updated_at'],'attention':sum(q['answer'] is None for q in p['questions'])+sum(c['status']!='resolved' for r in p['reviews'] if r['status']=='submitted' for c in r['comments'])} for p in s.list()]
        if action=='catalog': return {'agents':list(AGENTS.values()),'workflow':WORKFLOW}
        if action=='evaluation_benchmark': return evaluator_benchmark()
        if action=='terminal_commands':
            project=s.get(pid)
            command=['uv','run','--locked','ade','--home',str(s.home)]
            for option, path in (('--source',self.source),('--metadata',self.metadata)):
                if path:
                    command.extend([option,str(Path(path).expanduser().resolve())])
            return {
                'claude':join([*command,'claude','--project',project['id']]),
                'continue':join([*command,'continue',project['id']]),
                'path':join([*command,'path',project['id']]) if project.get('worktree') else None,
            }
        if action=='profile_change': return s.change_profile(pid,x['profile'],x['reason'])
        if action=='derive': return s.derive(pid,x['goal'],x.get('profile'),x.get('copy_artifacts',False),x.get('require_e2e'))
        if action=='ask_standalone':
            from .runtime import Provider
            from .store import ROOT
            agent=x.get('agent','coordinator-agent'); require(agent in AGENTS,'Unknown agent')
            require(isinstance(x['text'],str) and x['text'].strip(),'Question required')
            system=(ROOT/'agents'/f'{agent}.md').read_text()+'\nStandalone advisory question: no project artifacts, data reads or tool access. Return a concise answer; state uncertainty.'
            text,calls,_,usage=Provider().send(system,[{'role':'user','content':x['text']}],[])
            require(not calls,'Standalone asks cannot use tools')
            return {'answer':text,'usage':usage,'persisted':False}
        if action=='create': return s.create(x['goal'],x.get('profile'),x.get('evaluation_policy','on_request'),
                                             repo=repo_root(self.source),title=x.get('title'),
                                             require_e2e=x.get('require_e2e',False))
        if action=='rename': return s.rename(pid,x['title'])
        if action=='enable_acceptance':
            return acceptance.enable(s,pid)
        if action=='revise_acceptance':
            return acceptance.revise(s,pid,x['reason'])
        if action=='acceptance_disposition':
            return acceptance.set_disposition(s,pid,x['item_id'],x['reason'],x['excluded'])
        if action=='record_acceptance':
            return acceptance.record(s,pid,x['scenario_id'],x['scope'],x['inputs'],x['environment'],
                                     x.get('observations'),x['reference'],x.get('blocked_reason'))
        if action=='require_validation':
            return add_requirement(s,pid,x['kind'],x['paths'],x['scenario'],x['expected'],x['environment'])
        if action=='record_validation':
            return record_evidence(s,pid,x['check_id'],x['inputs'],x['status'],x['environment'],x['observed'],x['reference'])
        if action=='withdraw_validation':
            return withdraw_requirement(s,pid,x['check_id'],x['reason'])
        if action=='get':
            project = s.get(pid)
            if x.get('if_updated_at') == project['updated_at']:
                return {'unchanged': True}
            project.setdefault('title', project_title(project['goal']))
            project['runnable_jobs'] = [j['id'] for j in runnable_jobs(project)]
            project['missing_validation'] = missing_validation(project)
            project['validation_requirements'] = check_status(project)
            project['validation_kinds'] = CHECK_KINDS
            project['end_to_end_coverage'] = acceptance.coverage(project)
            project['coverage_blockers'] = acceptance.blockers(project, project['stage'])
            project['technical_spec'] = design_spec.current(project)
            project['technical_spec_pending'] = design_spec.needs_job(project)
            return project
        if action=='attempt': return attempt_record(s.get(pid), x['attempt_id'])
        if action=='answer': return s.answer(pid,x['question_id'],x['answer'])
        if action=='ask':
            with s.edit(pid) as p: event(p,'human_message',text=x['text'],actor='human')
            return s.queue(pid,'coordinator-agent',x['text'])
        if action=='queue': return s.queue(pid,x['agent'],x['task'])
        if action=='review_start': return s.new_review(pid,x['artifact_id'],x['version'])
        if action=='comment': return s.comment(pid,x['review_id'],x['start'],x['end'],x['quote'],x['text'])
        if action=='review_submit': return s.submit_review(pid,x['review_id'],x['decision'],x['quote'])
        if action=='resolve': return s.resolve_comment(pid,x['comment_id'])
        if action=='approve': return s.approve(pid,x['stage'],x['quote'],x.get('recommendation_attempts'))
        if action=='advance': return s.advance(pid)
        if action in ('pause','resume','recover'): return s.control(pid,action)
        if action=='lesson_decide': return s.decide_lesson(pid,x['lesson_id'],x['decision'],x['reason'])
        if action=='shared_settings': return s.shared_settings()
        if action=='preference_delete':
            return s.delete_preference(x['id'], x['version'])
        if action=='preference_save':
            if 'projects' in x or 'agents' in x:
                return s.save_preference(x['text'], enabled=x.get('enabled', True), pref_id=x.get('id'),
                                         version=x.get('version'), title=x['title'],
                                         projects=x['projects'], agents=x['agents'])
            return s.save_preference(x['text'], x['scope'], x.get('project'), x.get('enabled',True),
                                     x.get('id'), x.get('version'))
        if action=='lesson_update':
            return s.decide_lesson(x['source_project'], x['id'], x['status'], x['reason'], revision=x)
        if action=='memory': return s.memory(pid,x.get('scope','coordinator-agent'))
        if action=='proposal_decide':
            with s.edit(pid) as p:
                a=next((a for a in p['proposals'] if a['id']==x['proposal_id']),None); require(a,'Unknown proposal')
                require(a['status']=='proposed','Proposal already decided'); require(x['decision'] in ('accept','reject'),'Invalid decision')
                require(x.get('reason'),'Reason required'); require(a['stage']==p['stage'],'Proposal stage is stale')
                a.update(status=x['decision'],reason=x['reason'])
                if x['decision']=='accept':
                    for name in a['agents']: add_job(p,name,p['stage'],a['reason'])
                event(p,'proposal_decided',proposal=a['id'],decision=x['decision'],reason=x['reason'],actor='human')
            return a
        if action=='retry':
            with s.edit(pid) as p:
                j=next((j for j in p['jobs'] if j['id']==x['job_id']),None); require(j,'Unknown job')
                require(j['status'] in ('failed','blocked'),'Only failed or blocked jobs may be retried')
                require(x.get('reason'),'Human retry reason required')
                j.update(status='queued',attempts=0,tool_calls=0); event(p,'retry_authorized',job=j['id'],reason=x['reason'],actor='human')
            return j
        if action=='handoff':
            job=claim(s,pid); return packet(s,pid,job,self.source,self.metadata)
        if action=='complete': return completion(s,pid,x['job_id'],x['lease'],x['result'])
        if action=='tool': return tool_call(s,pid,x['job_id'],x['lease'],x['name'],x.get('arguments',{}),self.source,self.metadata)
        if action=='drive': return drive(s,pid,source=self.source,metadata=self.metadata)
        if action=='run': return run_next(s,pid,source=self.source,metadata=self.metadata)
        raise ValueError('Unknown action: '+str(action))
