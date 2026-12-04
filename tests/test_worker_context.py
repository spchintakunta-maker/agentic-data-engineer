import asyncio
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from ade.runtime import claim, completion, packet, tool_call
from ade.store import Store

REPORT = dict(summary='Checked replay key', artifact='SELECT order_id', status='complete',
              evidence=[], questions=[], feedback_responses=[])


class WorkerContextTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.store = Store(directory.name)
        self.pid = self.store.create('Review replay logic')['id']
        self.job = claim(self.store, self.pid)

    def test_direct_plan_and_optional_evaluation(self):
        args = dict(assignments=[dict(key='req', agent='requirements-agent', stage='requirements',
                                      task='Find replay key', acceptance='Record confirmed key')])
        def assign():
            return tool_call(self.store,self.pid,self.job['id'],self.job['lease'],'assign_work',args)
        self.assertEqual(assign(), assign())
        with self.assertRaises(ValueError):
            args['assignments'][0]['agent']='sql-builder-agent'
            assign()
        completion(self.store,self.pid,self.job['id'],self.job['lease'],REPORT)
        req = claim(self.store,self.pid)
        self.assertEqual(req['agent'],'requirements-agent')
        completion(self.store,self.pid,req['id'],req['lease'],REPORT | dict(request_evaluation=True))
        self.assertEqual(claim(self.store,self.pid)['agent'],'evaluation-agent')

    def test_optional_templates_are_scoped_and_saved_with_the_assignment(self):
        from ade.orchestration import TASK_TEMPLATES
        from ade.store import add_job

        completion(self.store,self.pid,self.job['id'],self.job['lease'],REPORT)
        with self.store.edit(self.pid) as project:
            project['stage'] = 'build'
            add_job(project, 'task-planner-agent', 'build', 'Plan the orders review')
        planner = claim(self.store, self.pid)
        catalog = packet(self.store, self.pid, planner)['context']['task_templates']
        self.assertIn('review_sql_replay', [t['id'] for t in catalog])
        self.assertNotIn('discover_schema', [t['id'] for t in catalog])
        build = dict(key='build', agent='sql-builder-agent', stage='build',
                     task='Implement orders replay', acceptance='Same total after replay')
        review = dict(key='review', agent='sql-review-agent', stage='build',
                      task='Review orders by order_id', acceptance='Revenue stays constant',
                      depends_on=['build'], template_id='review_sql_replay')
        def assign(spec):
            return tool_call(self.store, self.pid, planner['id'], planner['lease'],
                             'assign_work', {'assignments': [build, spec]})
        for invalid in ('missing', 'discover_schema'):
            with self.assertRaises(ValueError):
                assign(review | {'template_id': invalid})
        self.assertFalse(any(j.get('plan_key') for j in self.store.get(self.pid)['jobs']))
        ids = assign(review)
        with self.assertRaises(ValueError):
            assign(review | {'template_id': 'review_sql_join'})
        with patch.dict(TASK_TEMPLATES, clear=True):
            self.assertEqual(assign(review), ids)
            completion(self.store,self.pid,planner['id'],planner['lease'],REPORT)
            builder = claim(self.store,self.pid)
            self.assertNotIn('task_template', packet(self.store,self.pid,builder)['context']['assignment'])
            completion(self.store,self.pid,builder['id'],builder['lease'],REPORT)
            reviewer = claim(self.store,self.pid)
            context = packet(self.store,self.pid,reviewer)['context']
            saved = context['assignment']['task_template']
            self.assertEqual(saved['id'], 'review_sql_replay')
            self.assertIn('late records', saved['instructions'])
            self.assertEqual(context['task'], review['task'])
            self.assertEqual(context['dependency_results'][0]['job_id'], builder['id'])

    @unittest.skipUnless(importlib.util.find_spec('mcp'), 'install the mcp extra')
    def test_mcp_stdio_scoped_session(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        path = self.root/'packet.json'
        path.write_text(json.dumps(packet(self.store,self.pid,self.job)))
        async def check():
            params = StdioServerParameters(command=sys.executable,
                args=['-m','ade','--home',str(self.root),'mcp',str(path)])
            async with stdio_client(params) as (reader, writer), ClientSession(reader,writer) as session:
                await session.initialize()
                names = {t.name for t in (await session.list_tools()).tools}
                self.assertIn('assign_work',names)
                self.assertNotIn('approve',names)
                reply = await session.call_tool('get_assignment',{})
                self.assertEqual(json.loads(reply.content[0].text)['agent'],'coordinator-agent')
                self.assertFalse((await session.call_tool('submit_result',{'result':REPORT})).isError)
                self.assertTrue((await session.call_tool('get_assignment',{})).isError)
        asyncio.run(check())

    @unittest.skipUnless(importlib.util.find_spec('crewai'), 'install the crewai extra')
    def test_crewai_receives_prior_external_task_output(self):
        from ade.crew_runner import load_framework, run_job
        from ade.orchestration import TASK_TEMPLATES
        from ade.runtime import Provider
        from ade.store import add_job
        completion(self.store,self.pid,self.job['id'],self.job['lease'], REPORT | {'summary':'Assigned build'})
        with self.store.edit(self.pid) as p:
            p['stage']='build'
            builder = add_job(p,'sql-builder-agent','build','Implement replay')
            reviewer = add_job(p,'sql-review-agent','build','Review the replay key')
            reviewer.update(depends_on=[builder['id']], task_template=dict(TASK_TEMPLATES['review_sql_replay'], id='review_sql_replay'))
            add_job(p,'python-builder-agent','build','Independent python task')
        external = claim(self.store,self.pid)
        completion(self.store,self.pid,external['id'],external['lease'],REPORT)
        review = claim(self.store,self.pid)
        provider=Provider('openai-compatible','http://127.0.0.1:4000/v1/chat/completions','fixture')
        with patch('crewai_core.token_manager.TokenManager._get_secure_storage_path',return_value=self.root), patch.object(
                provider,'send',return_value=('Final Answer: '+json.dumps(REPORT),[],{},{})) as send:
            run_job(load_framework(),provider,self.store,packet(self.store,self.pid,review),None,None)
        prompt = json.dumps(send.call_args.args)
        self.assertIn(REPORT['summary'],prompt)
        self.assertIn(TASK_TEMPLATES['review_sql_replay']['expected_output'], prompt)
        self.assertNotIn('Independent python task', prompt)
