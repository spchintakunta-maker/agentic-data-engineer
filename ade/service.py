"""One command boundary shared by human CLI and local HTTP UI."""
import json
from .store import Store, AGENTS, WORKFLOW, add_job, event, require, uid
from .runtime import claim, packet, completion, tool_call, run_next, drive
from .checks import incremental_suite

class Service:
    def __init__(self,store,source=None,metadata=None): self.store=store; self.source=source; self.metadata=metadata
    def call(self,x):
        require(isinstance(x,dict),'JSON object required'); action=x.get('action'); s=self.store; pid=x.get('project_id')
        if action=='list': return [{'id':p['id'],'goal':p['goal'],'stage':p['stage'],'status':p['status'],'profile':p['profile'],'updated_at':p['updated_at'],'attention':sum(q['answer'] is None for q in p['questions'])+sum(c['status']!='resolved' for r in p['reviews'] if r['status']=='submitted' for c in r['comments'])} for p in s.list()]
        if action=='catalog': return {'agents':list(AGENTS.values()),'workflow':WORKFLOW}
        if action=='profile_change': return s.change_profile(pid,x['profile'],x['reason'])
        if action=='derive': return s.derive(pid,x['goal'],x.get('profile'),x.get('copy_artifacts',False))
        if action=='ask_standalone':
            from .runtime import Provider
            from .store import ROOT
            agent=x.get('agent','coordinator-agent'); require(agent in AGENTS,'Unknown agent')
            require(isinstance(x['text'],str) and x['text'].strip(),'Question required')
            system=(ROOT/'agents'/f'{agent}.md').read_text()+'\nStandalone advisory question: no project artifacts, data reads or tool access. Return a concise answer; state uncertainty.'
            text,calls,_,usage=Provider().send(system,[{'role':'user','content':x['text']}],[])
            require(not calls,'Standalone asks cannot use tools')
            return {'answer':text,'usage':usage,'persisted':False}
        if action=='create': return s.create(x['goal'],x.get('profile'))
        if action=='get': return s.get(pid)
        if action=='answer': return s.answer(pid,x['question_id'],x['answer'])
        if action=='ask':
            with s.edit(pid) as p: event(p,'human_message',text=x['text'],actor='human')
            return s.queue(pid,'coordinator-agent',x['text'])
        if action=='queue': return s.queue(pid,x['agent'],x['task'])
        if action=='review_start': return s.new_review(pid,x['artifact_id'],x['version'])
        if action=='comment': return s.comment(pid,x['review_id'],x['start'],x['end'],x['quote'],x['text'])
        if action=='review_submit': return s.submit_review(pid,x['review_id'],x['decision'],x['quote'])
        if action=='resolve': return s.resolve_comment(pid,x['comment_id'])
        if action=='approve': return s.approve(pid,x['stage'],x['quote'])
        if action=='advance': return s.advance(pid)
        if action in ('pause','resume','recover'): return s.control(pid,action)
        if action=='lesson_decide': return s.decide_lesson(pid,x['lesson_id'],x['decision'],x['reason'])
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
        if action=='demo':
            p=s.create('Validate synthetic incremental order loads','prototype'); pid=p['id']
            report=incremental_suite()
            s.artifact(pid,'demo-contract','Synthetic CDC contract','# Synthetic incremental contract\n\nOne row per order ID. Greater versions replace older versions. Equal versions are immutable. Deleted rows retain tombstones. The day field identifies a logical partition.\n\nThis is a runnable validation example, not a completed live-agent project.','architect-agent','requirements')
            s.artifact(pid,'demo-results','Executed local validation','# Executed synthetic validation\n\n'+ '\n'.join('- '+c['check']+': '+('PASS' if c['passed'] else 'FAIL') for c in report['checks'])+'\n\nScope: '+report['scope']+'\n\n```json\n'+json.dumps(report,indent=2)+'\n```','incremental-validation-agent','requirements')
            s.question(pid,'Which environment should the first real pipeline target?',options=['Local fixtures','Development warehouse','Design only'],recommended='Local fixtures')
            with s.edit(pid) as q: event(q,'demo_executed',report=report)
            return {'project_id':pid,'report':report,'note':'Real fixture execution; agent jobs are queued, not simulated as completed.'}
        raise ValueError('Unknown action: '+str(action))
