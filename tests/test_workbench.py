import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
import urllib.error
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
from ade.store import Store, Conflict, AGENTS, WORKFLOW, ROOT, fingerprint
from ade.runtime import claim, packet, completion, tool_call, Provider, run_next
from ade.service import Service
from ade.tools import Broker, source_path, SCHEMAS
from ade.checks import incremental_suite, UPSERT, validate, sql_fixture
from ade.server import LocalServer
from tests.design_fixture import SPEC

def result(text='Test artifact',**extra):
    return dict(summary='Test summary',artifact=text,status='complete',evidence=[],questions=[],feedback_responses=[],**extra)

class Base(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.home=Path(self.tmp.name); self.s=Store(self.home/'state'); self.p=self.s.create('Add a YAML file','config', evaluation_policy='always'); self.pid=self.p['id']
    def finish_stage_jobs(self):
        with self.s.edit(self.pid) as p:
            for j in p['jobs']:
                if j['stage']==p['stage']: j['status']='complete'
    def artifact(self,text='alpha beta gamma'):
        return self.s.artifact(self.pid,'spec','Specification',text,'config-builder-agent','requirements')

class StateTests(Base):
    def test_coordinator_can_name_project_without_overwriting_user_title(self):
        for existing in (None,'My orders work'):
            with self.subTest(existing=existing):
                project=self.s.create('Make replay safe and check daily revenue',title=existing)
                job=claim(self.s,project['id'])
                context=packet(self.s,project['id'],job)
                self.assertEqual('project_title' in context['completion_contract'],existing is None)
                completion(self.s,project['id'],job['id'],job['lease'],result(project_title='Safe order replay'))
                state=self.s.get(project['id'])
                self.assertEqual(state['title'],existing or 'Safe order replay')
                self.assertEqual(state['goal'],project['goal'])
                self.s.queue(project['id'],'requirements-agent','List consumers')
                specialist=claim(self.s,project['id'])
                with self.assertRaisesRegex(Conflict,'Only the coordinator'):
                    completion(self.s,project['id'],specialist['id'],specialist['lease'],
                               result(project_title='Different title'))
                self.assertEqual(self.s.get(project['id'])['title'],state['title'])

    def test_route_and_restart(self):
        self.assertEqual(self.p['profile'],'config'); self.assertEqual(Store(self.home/'state').get(self.pid)['goal'],self.p['goal'])
    def test_no_gate_bypass(self):
        with self.assertRaises(Conflict): self.s.advance(self.pid)
        with self.assertRaises(Conflict): self.s.approve(self.pid,'requirements','yes')
        self.finish_stage_jobs()
        with self.assertRaises(Conflict): self.s.advance(self.pid)
        self.s.approve(self.pid,'requirements','I approve the defined scope')
        self.assertEqual(self.s.advance(self.pid)['stage'],'discover')
    def test_change_invalidates_gate_and_downstream(self):
        self.artifact(); self.finish_stage_jobs(); self.s.approve(self.pid,'requirements','Approved'); self.s.advance(self.pid)
        self.artifact('changed text'); p=self.s.get(self.pid)
        self.assertEqual(p['stage'],'requirements'); self.assertTrue(p['approvals']['requirements']['stale'])
        with self.assertRaises(Conflict): self.s.advance(self.pid)
    def test_single_answer_and_memory(self):
        q=self.s.question(self.pid,'Which grain?'); self.s.answer(self.pid,q['id'],'One row per user')
        with self.assertRaises(Conflict): self.s.answer(self.pid,q['id'],'Something else')
        self.assertEqual(self.s.memory(self.pid,'coordinator-agent')['project'][0]['text'],'One row per user')
    def test_review_batch_is_inert_until_submit(self):
        self.artifact(); r=self.s.new_review(self.pid,'spec',1); before=len(self.s.get(self.pid)['jobs'])
        c=self.s.comment(self.pid,r['id'],0,5,'alpha','Clarify alpha')
        self.assertEqual(len(self.s.get(self.pid)['jobs']),before)
        self.s.submit_review(self.pid,r['id'],'request_changes','Please make my requested changes')
        p=self.s.get(self.pid); self.assertEqual(len(p['jobs']),before+1); self.assertEqual(p['reviews'][0]['comments'][0]['status'],'submitted')
        self.assertIn(c['id'],p['jobs'][-1]['feedback'])
    def test_review_anchor_and_stale_version(self):
        self.artifact(); r=self.s.new_review(self.pid,'spec',1)
        with self.assertRaises(Conflict): self.s.comment(self.pid,r['id'],0,5,'wrong','Feedback')
        self.s.comment(self.pid,r['id'],0,5,'alpha','Feedback'); self.artifact('new')
        with self.assertRaises(Conflict): self.s.submit_review(self.pid,r['id'],'request_changes','Change it')
        self.assertEqual(self.s.get(self.pid)['artifacts']['spec']['versions'][0]['body'],'alpha beta gamma')
    def test_review_same_text_new_version_is_stale(self):
        self.artifact(); r=self.s.new_review(self.pid,'spec',1); self.artifact('different'); self.artifact()
        with self.assertRaises(Conflict): self.s.submit_review(self.pid,r['id'],'approve','Approve')
    def test_comments_block_approval(self):
        self.artifact(); r=self.s.new_review(self.pid,'spec',1); self.s.comment(self.pid,r['id'],0,5,'alpha','Clarify')
        self.finish_stage_jobs()
        with self.assertRaises(Conflict): self.s.approve(self.pid,'requirements','yes')
    def test_scoped_lesson_promotion(self):
        l=self.s.propose_lesson(self.pid,'Preserve tombstones','sql-builder-agent','fixture report','Hard-delete contracts differ')
        self.assertEqual(self.s.memory(self.pid,'sql-builder-agent')['lessons'],[])
        self.s.decide_lesson(self.pid,l['id'],'approve','Verified against fixtures')
        self.assertEqual(len(self.s.memory(self.pid,'sql-builder-agent')['lessons']),1)
        self.assertEqual(self.s.memory(self.pid,'dag-builder-agent')['lessons'],[])
    def test_project_questions_block_completion(self):
        self.finish_stage_jobs(); self.s.question(self.pid,'Unknown definition')
        with self.assertRaises(Conflict): self.s.approve(self.pid,'requirements','yes')
    def test_read_only_worker_cannot_approve(self):
        j=claim(self.s,self.pid)
        with self.assertRaises(Conflict): tool_call(self.s,self.pid,j['id'],j['lease'],'approve',{})
    def test_lease_and_single_worker(self):
        j=claim(self.s,self.pid)
        with self.assertRaises(Conflict): claim(self.s,self.pid)
        with self.assertRaises(Conflict): completion(self.s,self.pid,j['id'],'bad',result())
        completion(self.s,self.pid,j['id'],j['lease'],result())
        with self.assertRaises(Conflict): completion(self.s,self.pid,j['id'],j['lease'],result())
    def test_pause_recover_invalidates_old_worker(self):
        j=claim(self.s,self.pid); self.s.control(self.pid,'pause'); self.s.control(self.pid,'recover'); self.s.control(self.pid,'resume')
        with self.assertRaises(Conflict): completion(self.s,self.pid,j['id'],j['lease'],result())
        self.assertEqual(claim(self.s,self.pid)['id'],j['id'])
    def test_evaluator_prioritized_and_revision_bounded(self):
        subject=claim(self.s,self.pid); completion(self.s,self.pid,subject['id'],subject['lease'],result())
        evaluator=claim(self.s,self.pid); self.assertEqual(evaluator['agent'],'evaluation-agent')
        completion(self.s,self.pid,evaluator['id'],evaluator['lease'],result(verdict='revise',findings=['Missing input contract']))
        revised=claim(self.s,self.pid); self.assertEqual(revised['id'],subject['id'])
    def test_feedback_requires_response_and_human_resolution(self):
        self.artifact(); r=self.s.new_review(self.pid,'spec',1); c=self.s.comment(self.pid,r['id'],0,5,'alpha','Clarify')
        self.s.submit_review(self.pid,r['id'],'request_changes','Please clarify')
        with self.s.edit(self.pid) as p:
            for j in p['jobs']:
                if c['id'] not in j['feedback']: j['status']='complete'
        j=claim(self.s,self.pid)
        with self.assertRaises(Conflict): completion(self.s,self.pid,j['id'],j['lease'],result('New artifact'))
        body=result('Clarified alpha'); body['feedback_responses']=[{'comment_id':c['id'],'response':'Clarified meaning','evidence':'Updated artifact'}]
        completion(self.s,self.pid,j['id'],j['lease'],body)
        self.assertEqual(self.s.get(self.pid)['reviews'][0]['comments'][0]['status'],'addressed')
        self.s.resolve_comment(self.pid,c['id']); self.assertEqual(self.s.get(self.pid)['reviews'][0]['comments'][0]['status'],'resolved')
    def test_packet_scopes_skills(self):
        j=claim(self.s,self.pid); pkt=packet(self.s,self.pid,j)
        self.assertIn('## Responsibility',pkt['system']); self.assertNotIn('# SQL task design section',pkt['system'])
    def test_failed_provider_no_false_completion(self):
        class Bad:
            def send(self,*args): raise RuntimeError('network unavailable')
        with self.assertRaises(RuntimeError): run_next(self.s,self.pid,Bad())
        p=self.s.get(self.pid); self.assertEqual(p['jobs'][0]['status'],'failed'); self.assertEqual(p['artifacts'],{})
    def test_provider_scripted_loop_and_evidence(self):
        class Fake:
            kind='openai-compatible'
            def __init__(self): self.n=0
            def send(self,*args):
                self.n+=1
                if self.n==1: return '',[{'id':'t1','name':'list_artifacts','arguments':{}}],{'role':'assistant','content':''},{}
                return json.dumps(result()),[],{'role':'assistant','content':''},{}
            def tool_message(self,results): return [{'role':'user','content':json.dumps(results)}]
        out=run_next(self.s,self.pid,Fake()); self.assertEqual(out['status'],'evaluating')
        self.assertTrue(any(e['type']=='tool_result' for e in self.s.get(self.pid)['events']))
    def test_question_choices_are_validated(self):
        j=claim(self.s,self.pid); r=result(); r['questions']=[{'text':'What?','options':['A'],'recommended':'B'}]
        with self.assertRaises(Conflict): completion(self.s,self.pid,j['id'],j['lease'],r)
    def test_direct_specialist_retains_gates(self):
        self.s.queue(self.pid,'incremental-validation-agent','Check the fixture')
        with self.assertRaises(Conflict): self.s.advance(self.pid)
    def test_export_does_not_include_capability(self):
        from ade.export import export_project
        j=claim(self.s,self.pid); out=self.home/'export'; export_project(self.s,self.pid,out)
        self.assertNotIn(j['lease'],(out/'project.json').read_text())

class CheckTests(unittest.TestCase):
    def test_real_multirun_suite(self):
        r=incremental_suite(); self.assertEqual(r['status'],'passed'); self.assertGreaterEqual(len(r['checks']),9)
    def test_mutation_missing_version_guard_fails(self):
        r=incremental_suite(UPSERT.replace(' WHERE excluded.version>target.version',''))
        self.assertEqual(r['status'],'failed'); self.assertTrue(any(c['check']=='older version cannot overwrite newer' and not c['passed'] for c in r['checks']))
    def test_mutation_insert_only_fails(self): self.assertEqual(incremental_suite('INSERT OR IGNORE INTO target SELECT * FROM incoming')['status'],'failed')
    def test_quality_detects_duplicates_and_orphans(self):
        self.assertEqual(validate([{'id':1,'parent':8},{'id':1,'parent':9}],keys=['id'],references={'parent':[8]})['status'],'failed')
    def test_sql_read_and_write_denial(self):
        self.assertEqual(sql_fixture('SELECT SUM(amount) FROM fixture',[{'amount':2},{'amount':3}])['rows'],[(5,)])
        with self.assertRaises(sqlite3.Error): sql_fixture('DELETE FROM fixture',[{'amount':2}])
    def test_no_external_sql_attachment(self):
        with self.assertRaises(sqlite3.Error): sql_fixture("ATTACH DATABASE '/tmp/ade-test-no-create.db' AS other",[{'id':1}])
    def test_sql_resource_limit(self):
        with self.assertRaises(sqlite3.Error): sql_fixture('WITH RECURSIVE cnt(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM cnt) SELECT sum(x) FROM cnt',[{'id':1}])

class ToolTests(Base):
    def test_discovery_path_boundaries(self):
        root=self.home/'source'; root.mkdir(); (root/'ok.py').write_text('x=1'); (root/'.env').write_text('private'); (root/'credentials.json').write_text('{}')
        self.assertEqual(source_path(root,'ok.py').read_text(),'x=1')
        for p in ('../outside.py','.env','credentials.json','/etc/passwd'):
            with self.assertRaises(Conflict): source_path(root,p)
        (root/'escape.py').symlink_to('/etc/passwd')
        with self.assertRaises(Conflict): source_path(root,'escape.py')
    def test_metadata_agent_cannot_profile(self):
        b=Broker(self.s,self.pid,{'id':'m','agent':'metadata-discovery-agent'})
        with self.assertRaises(Conflict): b.call('profile_fixture',{'rows':[{'id':1}]})
    def test_metadata_rejects_rows(self):
        f=self.home/'meta.json'; f.write_text('[{"name":"x","rows":[1]}]')
        b=Broker(self.s,self.pid,{'id':'m','agent':'metadata-discovery-agent'},metadata=f)
        with self.assertRaises(Conflict): b.call('read_metadata',{})
    def test_all_agent_tools_and_skills_exist(self):
        for a in AGENTS.values():
            self.assertTrue(a['name'].endswith('-agent'))
            self.assertTrue(set(a['tools'])<=set(SCHEMAS))
            for skill in a['skills']: self.assertTrue((ROOT/'skills'/skill/'SKILL.md').is_file())
    def test_every_profile_has_mandatory_stages(self):
        for p in WORKFLOW['profiles'].values():
            self.assertEqual(set(p),set(WORKFLOW['stages']))
            for names in p.values(): self.assertTrue(set(names)<=set(AGENTS))

class ProjectsRootTests(unittest.TestCase):
    def test_cli_and_store_share_root_and_respect_overrides(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {'ADE_PROJECTS_ROOT': str(root/'projects'), 'ADE_HOME': str(root/'legacy')}
            with unittest.mock.patch.dict(os.environ, env):
                project = Store().create('Shared workspace')
                result = subprocess.check_output([sys.executable, '-m', 'ade', 'call', '{"action":"list"}'], cwd=ROOT)
                self.assertEqual(json.loads(result)['result'][0]['id'], project['id'])
                self.assertEqual(Store(root/'override').home, (root/'override').resolve())
                self.assertFalse((root/'legacy').exists())
                del os.environ['ADE_PROJECTS_ROOT']
                self.assertEqual(Store().home, (root/'legacy').resolve())


class HTTPTests(Base):
    def setUp(self):
        super().setUp(); self.server=LocalServer(Service(self.s),port=0)
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
        self.addCleanup(self.server.server_close); self.addCleanup(self.server.shutdown)
    def request(self,body,**headers):
        h={'Origin':self.server.origin,'Content-Type':'application/json',**headers}
        req=urllib.request.Request(self.server.origin+'/api',data=json.dumps(body).encode(),headers=h)
        return urllib.request.urlopen(req,timeout=3)
    def test_ui_cli_share_state(self):
        q=self.s.question(self.pid,'Pick a key')
        with self.request({'action':'answer','project_id':self.pid,'question_id':q['id'],'answer':'order_id'}) as r: self.assertEqual(r.status,200)
        self.assertEqual(Store(self.home/'state').get(self.pid)['questions'][0]['answer'],'order_id')
    def test_loopback_origin_denials(self):
        for h in ({'Origin':'http://evil.test'},{'Origin':''},{'Origin':'null'},{'Host':'evil.test'}):
            with self.assertRaises(urllib.error.HTTPError) as c: self.request({'action':'list'},**h)
            self.assertEqual(c.exception.code,403)
    def test_reject_form_submission(self):
        with self.assertRaises(urllib.error.HTTPError) as c:
            self.request({'action':'list'}, **{'Content-Type':'text/plain'})
        self.assertEqual(c.exception.code,415)
    def test_static_ui(self):
        with urllib.request.urlopen(self.server.origin) as r:
            self.assertIn(b'Agentic Data Engineer',r.read()); self.assertIn("frame-ancestors 'none'",r.headers['Content-Security-Policy'])
    def test_evaluation_benchmark_is_read_only(self):
        with patch('ade.runtime.Provider') as provider:
            with self.request({'action':'evaluation_benchmark'}) as response:
                report=json.load(response)['result']
            provider.assert_not_called()
        self.assertEqual({case['split'] for case in report['cases']},{'holdout','regression'})
        self.assertEqual(len(report['dataset_hash']),64)
    def test_project_archive_and_dashboard_snapshot_omit_worker_lease(self):
        self.artifact('Open the requirements checklist')
        lease=claim(self.s,self.pid)['lease']
        with self.request({'action':'get','project_id':self.pid}) as response:
            self.assertNotIn('lease',json.load(response)['result']['jobs'][0])
        with self.request({'action':'pause','project_id':self.pid}) as response:
            self.assertNotIn('lease',json.load(response)['result']['jobs'][0])
        with self.request({'action':'export_archive','project_id':self.pid}) as response:
            self.assertEqual(response.headers.get_content_type(),'application/zip')
            with ZipFile(BytesIO(response.read())) as archive:
                self.assertIn('decisions.md',archive.namelist())
                self.assertIn('artifacts/001-v1.md',archive.namelist())
                self.assertNotIn(lease.encode(),archive.read('project.json'))
        self.assertEqual(self.s.get(self.pid)['jobs'][0]['lease'],lease)
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request({'action':'export_archive','project_id':self.pid},Origin='http://invalid.test')
        self.assertEqual(error.exception.code,403)
    def test_terminal_commands_target_the_dashboard_project_store(self):
        from shlex import split
        self.server.service.source=self.home/'source with spaces'
        with self.request({'action':'terminal_commands','project_id':self.pid}) as response:
            commands=json.load(response)['result']
        args=split(commands['claude'])
        self.assertEqual(args[-3:],['claude','--project',self.pid])
        self.assertEqual(args[args.index('--home')+1],str(self.s.home))
        self.assertEqual(args[args.index('--source')+1],str(self.server.service.source.resolve()))
        self.assertIsNone(commands['path'])
    def test_unknown_actions_fail(self):
        with self.assertRaises(urllib.error.HTTPError) as c: self.request({'action':'delete_everything'})
        self.assertEqual(c.exception.code,400)

    def test_project_title_is_short_and_rename_preserves_the_goal(self):
        goal='Build an orders pipeline. Keep the original goal available to its agents.'
        with self.request({'action':'create','goal':goal}) as response:
            project=json.load(response)['result']
        self.assertEqual(project['title'],'Build an orders pipeline')
        pid=project['id']
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request({'action':'rename','project_id':pid,'title':' '})
        self.assertEqual(error.exception.code,400)
        with self.request({'action':'rename','project_id':pid,'title':'Safe order retries'}) as response:
            self.assertEqual(json.load(response)['result'],'Safe order retries')
        renamed=self.s.get(pid)
        self.assertEqual(renamed['goal'],goal)
        self.assertEqual(renamed['jobs'][0]['task'],goal)

    def test_background_run_keeps_reads_responsive_and_rejects_a_second_run(self):
        running, release=threading.Event(), threading.Event()
        dispatch=self.server.service.call

        def request(data):
            if data['action']=='run':
                running.set()
                release.wait(5)
                raise ValueError('Test runner unavailable')
            return dispatch(data)

        with patch.object(self.server.service,'call',side_effect=request):
            try:
                run={'action':'run','project_id':self.pid}
                with self.request(run) as response:
                    self.assertEqual(response.status,202)
                self.assertTrue(running.wait(2))
                get={'action':'get','project_id':self.pid}
                with self.request(get) as response:
                    snapshot=json.load(response)['result']
                self.assertTrue(snapshot['dashboard_running'])
                with self.request(dict(get,if_updated_at=snapshot['updated_at'])) as response:
                    self.assertEqual(json.load(response)['result'],{'unchanged':True,'dashboard_running':True})
                with self.assertRaises(urllib.error.HTTPError) as error:
                    self.request(dict(run,action='drive'))
                self.assertEqual(error.exception.code,409)
            finally:
                release.set()
            deadline=time.monotonic()+3
            while True:
                with self.request(get) as response:
                    snapshot=json.load(response)['result']
                if not snapshot['dashboard_running'] or time.monotonic()>=deadline:
                    break
                time.sleep(.02)
        self.assertFalse(snapshot['dashboard_running'])
        self.assertEqual(snapshot['events'][-1]['type'],'execution_request_failed')
        self.assertEqual(snapshot['events'][-1]['error'],'Test runner unavailable')

class ProviderTests(unittest.TestCase):
    def test_reject_remote_plain_http(self):
        with self.assertRaises(Conflict): Provider(endpoint='http://example.com/v1/chat/completions',model='test')
    def test_no_implicit_provider(self):
        with unittest.mock.patch.dict(os.environ,{'ADE_ENDPOINT':'','ADE_MODEL':''}):
            with self.assertRaises(Conflict): Provider()

# Import explicitly; unittest does not guarantee exposing mock until imported.
import unittest.mock
if __name__=='__main__': unittest.main()

class ExtendedTests(Base):
    def test_workspace_write_read_syntax_and_history(self):
        j={'id':'builder','agent':'python-builder-agent','stage':'build'}; b=Broker(self.s,self.pid,j)
        a=b.call('write_workspace',{'path':'models/task.py','text':'def transform(x):\n    return x + 1\n'})
        self.assertEqual(a['version'],1)
        self.assertEqual(b.call('check_workspace',{'path':'models/task.py'})['status'],'passed')
        b.call('write_workspace',{'path':'models/task.py','text':'def broken(:\n'})
        self.assertEqual(b.call('check_workspace',{'path':'models/task.py'})['status'],'failed')
        with self.assertRaises(Conflict): b.call('write_workspace',{'path':'../escape.py','text':'bad'})
        other=Broker(self.s,self.pid,{'id':'other','agent':'sql-builder-agent','stage':'build'})
        with self.assertRaises(Conflict): other.call('write_workspace',{'path':'models/task.py','text':'overwrite'})
    def test_full_workflow_with_scripted_model_stops_at_each_gate(self):
        from ade.runtime import drive
        class Fake:
            def send(self,system,messages,tools):
                context=json.loads(messages[0]['content'])
                extra={'verdict':'pass','findings':[]} if 'evaluation_subject' in context else {}
                if context['stage']=='design' and 'assignment_targets' in context:
                    if 'architect-agent' in context['assignment_targets'] and 'requirements-agent' in context['assignment_targets']:
                        extra['assignments']=[dict(key='design',agent='architect-agent',stage='design',task='Plan design',acceptance='Plan')]
                    elif context['task']=='Plan design':
                        extra['assignments']=[
                            dict(key='impact',agent='change-impact-agent',stage='design',task='Check impact',acceptance='Report'),
                            dict(key='final',agent='architect-agent',stage='design',task='Finalize design',acceptance='Design',depends_on=['impact'])]
                body = SPEC if 'technical_spec' in context else 'Scripted orchestration test, not real model evidence.'
                return json.dumps(result(body,**extra)),[],{'role':'assistant','content':''},{}
        stages=[]
        for _ in range(10):
            r=drive(self.s,self.pid,Fake()); p=self.s.get(self.pid)
            if p['status']=='done': break
            self.assertEqual(r['reason'],'human_approval'); stages.append(p['stage'])
            self.s.approve(self.pid,p['stage'],'Test fixture human approval')
        self.assertEqual(stages,WORKFLOW['gates']); self.assertEqual(self.s.get(self.pid)['status'],'done')
    def test_revision_budget_stops_at_three(self):
        subject=claim(self.s,self.pid)
        for attempt in range(3):
            completion(self.s,self.pid,subject['id'],subject['lease'],result('Revision '+str(attempt)))
            judge=claim(self.s,self.pid); self.assertEqual(judge['agent'],'evaluation-agent')
            completion(self.s,self.pid,judge['id'],judge['lease'],result(verdict='revise',findings=['Fixture rejection']))
            if attempt<2: subject=claim(self.s,self.pid)
        j=next(j for j in self.s.get(self.pid)['jobs'] if j['id']==subject['id'])
        self.assertEqual(j['status'],'blocked'); self.assertEqual(j['attempts'],3)
    def test_unicode_review_offsets(self):
        self.artifact('A 🦕 contract'); r=self.s.new_review(self.pid,'spec',1)
        c=self.s.comment(self.pid,r['id'],2,3,'🦕','Explain this symbol')
        self.assertEqual(c['quote'],'🦕')
    def test_metadata_discovery_has_no_source_read(self):
        b=Broker(self.s,self.pid,{'id':'m','agent':'metadata-discovery-agent'})
        with self.assertRaises(Conflict): b.call('read_source',{'path':'rows.json'})
    def test_completed_fixture_snapshots_are_immutable(self):
        report=incremental_suite()
        late=next(c for c in report['checks'] if c['check']=='late arrival and historical update')
        self.assertEqual(len(late['expected']),4); self.assertEqual(late['expected'][1][-1],0)
        self.assertEqual(late['actual'],late['expected'])
    def test_export_preserves_actual_generated_files(self):
        from ade.export import export_project
        b=Broker(self.s,self.pid,{'id':'b','agent':'sql-builder-agent','stage':'build'})
        b.call('write_workspace',{'path':'models/orders.sql','text':'SELECT 1 AS id;'})
        dest=self.home/'out'; export_project(self.s,self.pid,dest)
        self.assertEqual((dest/'workspace/models/orders.sql').read_text(),'SELECT 1 AS id;')

class AdapterHTTPTests(unittest.TestCase):
    def test_both_wire_protocols(self):
        from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
        for kind in ('openai-compatible','anthropic'):
            received=[]
            class Handler(BaseHTTPRequestHandler):
                def log_message(self,*a): pass
                def do_POST(self):
                    received.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                    r={'content':[{'type':'text','text':json.dumps(result())}]} if kind=='anthropic' else {'choices':[{'message':{'role':'assistant','content':json.dumps(result())}}]}
                    payload=json.dumps(r).encode(); self.send_response(200); self.send_header('Content-Length',str(len(payload))); self.end_headers(); self.wfile.write(payload)
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler); threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                p=Provider(kind,f'http://127.0.0.1:{server.server_port}/model','test-model','test-key')
                text,calls,assistant,usage=p.send('System contract',[{'role':'user','content':'Task'}],[])
                self.assertEqual(json.loads(text)['status'],'complete'); self.assertEqual(calls,[])
                self.assertEqual(received[0]['model'],'test-model')
                if kind=='anthropic': self.assertEqual(received[0]['system'],'System contract')
                else: self.assertEqual(received[0]['messages'][0]['role'],'system')
            finally: server.shutdown(); server.server_close()

class ProfileTests(Base):
    def test_profile_change_restarts_gates(self):
        self.finish_stage_jobs(); self.s.approve(self.pid,'requirements','Approved original scope')
        p=self.s.change_profile(self.pid,'pipeline','Scope includes a new ingestion pipeline')
        self.assertEqual(p['profile'],'pipeline'); self.assertTrue(p['archived_jobs']); self.assertTrue(p['approvals']['requirements']['stale'])
        with self.assertRaises(Conflict): self.s.advance(self.pid)
    def test_derived_project_never_inherits_approval(self):
        self.artifact(); self.finish_stage_jobs(); self.s.approve(self.pid,'requirements','Original approval')
        child=self.s.derive(self.pid,'Related project',copy_artifacts=True)
        self.assertEqual(child['approvals'],{}); self.assertTrue(child['artifacts']); self.assertEqual(child['lineage']['parent_project'],self.pid)
    def test_standalone_ask_has_no_tools_or_project(self):
        with unittest.mock.patch('ade.runtime.Provider') as factory:
            factory.return_value.send.return_value=('An advisory answer',[],{}, {})
            before=len(self.s.list()); response=Service(self.s).call({'action':'ask_standalone','text':'What is idempotency?'})
            self.assertEqual(len(self.s.list()),before); self.assertFalse(response['persisted'])
            self.assertEqual(factory.return_value.send.call_args.args[-1],[])

class CLITests(Base):
    def command(self,body):
        return subprocess.run([sys.executable,'-m','ade','--home',str(self.home/'state'),'call','-'],input=json.dumps(body),text=True,capture_output=True,cwd=ROOT)
    def test_cli_json_round_trip(self):
        r=self.command({'action':'get','project_id':self.pid}); self.assertEqual(r.returncode,0)
        self.assertEqual(json.loads(r.stdout)['result']['id'],self.pid)
    def test_cli_failure_nonzero_one_json(self):
        r=self.command({'action':'approve','project_id':self.pid,'stage':'requirements','quote':'Premature'})
        self.assertEqual(r.returncode,1); self.assertFalse(json.loads(r.stdout)['ok'])
    def test_external_harness_bridge(self):
        handoff=self.command({'action':'handoff','project_id':self.pid}); self.assertEqual(handoff.returncode,0)
        file=self.home/'packet.json'; file.write_text(handoff.stdout)
        inputs=[{'action':'tool','name':'list_artifacts','arguments':{}},{'action':'approve','quote':'Not human'},{'action':'complete','result':result('External test completion')}]
        r=subprocess.run([sys.executable,'scripts/harness_bridge.py',str(file),'--home',str(self.home/'state')],input='\n'.join(json.dumps(x) for x in inputs)+'\n',text=True,capture_output=True,cwd=ROOT)
        self.assertEqual(r.returncode,0); lines=[json.loads(x) for x in r.stdout.splitlines()]
        self.assertTrue(lines[0]['ok']); self.assertFalse(lines[1]['ok']); self.assertTrue(lines[2]['ok'])
