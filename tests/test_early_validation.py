import tempfile
import unittest

from ade.runtime import claim, completion, drive, packet, tool_call
from ade.store import Store, add_job


class EarlyValidationTests(unittest.TestCase):
    def test_published_revisions_run_before_stage_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(directory)
            pid = store.create('Test an orders build')['id']
            with store.edit(pid) as p:
                p['stage']='build'
                job = add_job(p,'sql-builder-agent','build','Write the model')
            def finish(j, **fields):
                return completion(store,pid,j['id'],j['lease'],dict(status='complete',summary='Test report',
                    artifact='Report',questions=[],evidence=[],feedback_responses=[]) | fields)
            check_ids=[]
            for n in (1,2):
                builder=claim(store,pid)
                self.assertEqual(job['id'],builder['id'])
                ref=tool_call(store,pid,builder['id'],builder['lease'],'write_workspace',
                              dict(path='orders.sql',text=f'select {n}'))
                finish(builder)
                with self.assertRaises(ValueError):
                    store.advance(pid)
                check=claim(store,pid)
                check_ids.append(check['id'])
                self.assertEqual(check['agent'],'testing-lead-agent')
                ctx=packet(store,pid,check)['context']
                self.assertEqual((ctx['project_stage'],ctx['stage']),('build','validate'))
                self.assertEqual(ctx['validation_inputs'][builder['id']]['files'],[ref])
                with self.assertRaises(ValueError):
                    finish(check, validation_outcome='passed')
                with self.assertRaises(ValueError):
                    finish(check, validation_outcome='needs_fix', evidence=['duplicate'])
                finish(check, validation_outcome='passed', evidence=['Checked synthetic SQL result'])
                if n==1:
                    with store.edit(pid) as p:
                        next(j for j in p['jobs'] if j['id']==builder['id'])['status']='queued'
            self.assertEqual(check_ids[0],check_ids[1])
            store.advance(pid)
            self.assertEqual(drive(store,pid)['reason'],'human_approval')
            with self.assertRaises(ValueError):
                store.advance(pid)
            store.approve(pid,'validate','Test fixture approves v2')
            self.assertEqual(store.advance(pid)['stage'],'release')
            history=[a for a in store.get(pid)['attempts'].values() if a['job_id']==check_ids[0]]
            self.assertEqual([a['validation_inputs'][job['id']]['files'][0]['version'] for a in history],[1,2])

    def test_failed_check_routes_repair_and_retests_before_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            store=Store(directory)
            pid=store.create('Repair orders')['id']
            with store.edit(pid) as p:
                p['stage']='build'
                add_job(p,'sql-builder-agent','build','Implement orders')
            def finish(j, **fields):
                return completion(store,pid,j['id'],j['lease'],dict(status='complete',summary='Fixture',
                    artifact='Report',questions=[],evidence=[],feedback_responses=[]) | fields)
            def tool(j,name,**args):
                return tool_call(store,pid,j['id'],j['lease'],name,args)
            def take(role):
                j=claim(store,pid)
                self.assertEqual(j['agent'],role+'-agent')
                return j
            builder=take('sql-builder')
            ref=tool(builder,'write_workspace',path='orders.sql',text='select 1')
            finish(builder)
            first=take('testing-lead')
            def consult(j,target):
                tool(j,'request_handoff',target=target+'-agent',kind='consultation',
                     task='Repair the duplicate and verify the result',artifact_ids=[ref['artifact_id']])
            consult(first,'development-lead')
            finish(first,validation_outcome='needs_fix',evidence=['Duplicate found'])
            dev=take('development-lead')
            consult(dev,'sql-builder')
            finish(dev)
            repair=take('sql-builder')
            tool(repair,'write_workspace',path='orders.sql',text='select distinct 1')
            finish(repair)
            checked=False
            while any(j['status']=='queued' and j['stage']=='validate' for j in store.get(pid)['jobs']):
                j=claim(store,pid)
                if j.get('validation_inputs'):
                    self.assertEqual(j['validation_family'],first['id'])
                    self.assertEqual(j['validation_inputs'][repair['id']]['files'][0]['version'],2)
                    finish(j,validation_outcome='passed',evidence=['Verified the revised query'])
                    checked=True
                else:
                    finish(j)
            self.assertTrue(checked)
            store.advance(pid)
            self.assertEqual(drive(store,pid)['reason'],'human_approval')
