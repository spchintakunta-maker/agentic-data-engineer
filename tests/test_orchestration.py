import tempfile
import unittest
from ade.store import Store, AGENTS, WORKFLOW, add_job
from ade.runtime import claim, completion, tool_call, packet
from tests.design_fixture import SPEC


class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.s = Store(self.tmp.name)
        self.pid = self.s.create('Revenue pipeline', evaluation_policy='always')['id']
        with self.s.edit(self.pid) as p:
            p['stage'] = 'build'
            for j in p['jobs']: j['status'] = 'complete'
            add_job(p, 'development-lead-agent', 'build', 'Integrate build')
        self.s.artifact(self.pid, 'contract', 'Design', 'Settled revenue v1', 'architect-agent', 'design')

    def finish(self, job, verdict=None, body='Evidence report'):
        result = dict(summary='Result', artifact=body, status='complete', evidence=[],
                      questions=[], feedback_responses=[])
        if verdict: result.update(verdict=verdict, findings=[])
        return completion(self.s, self.pid, job['id'], job['lease'], result)

    def evaluate(self):
        job = claim(self.s, self.pid)
        self.assertEqual(job['agent'], 'evaluation-agent')
        self.finish(job, 'pass')

    def ask(self, job, target='architect-agent', kind='consultation'):
        return tool_call(self.s,self.pid,job['id'],job['lease'],'request_handoff',
                         dict(target=target,kind=kind,task='Clarify join grain',artifact_ids=['contract']))

    def test_direct_consultation_returns_versioned_response(self):
        lead = claim(self.s,self.pid)
        self.ask(lead)
        self.assertFalse(any(e['type']=='handoff_dispatched' for e in self.s.get(self.pid)['events']))
        self.finish(lead); self.evaluate()
        architect = claim(self.s,self.pid)
        self.assertEqual(architect['agent'],'architect-agent')
        pkt = packet(self.s,self.pid,architect)
        self.assertEqual(pkt['context']['handoff_evidence'][0]['body'],'Settled revenue v1')
        self.finish(architect,body='Use settlement id'); self.evaluate()
        reply = claim(self.s,self.pid)
        self.assertEqual(reply['agent'],'development-lead-agent')
        response = packet(self.s, self.pid, reply)['context']['dependency_results'][0]
        self.assertEqual(response['artifact_id'], architect['id'])
        self.assertEqual(response['version'], 1)
        self.assertEqual(response['completion']['artifact'], 'Use settlement id')
        self.assertEqual(self.s.get(self.pid)['stage'],'build')

    def test_rejected_request_is_not_dispatched(self):
        lead=claim(self.s,self.pid); self.ask(lead); self.finish(lead)
        evaluator=claim(self.s,self.pid); self.finish(evaluator,'revise')
        revised=claim(self.s,self.pid)
        self.assertNotIn('handoff_requests',revised)
        self.finish(revised); self.evaluate()
        self.assertFalse(any(e['type']=='handoff_dispatched' for e in self.s.get(self.pid)['events']))

    def test_design_change_reopens_gates_and_orders_impact_first(self):
        with self.s.edit(self.pid) as p:
            p['approvals']={g:dict(stale=False,fingerprint='old',quote='Approved') for g in ['requirements','design','task-plan','validate','release']}
        lead=claim(self.s,self.pid); self.ask(lead,kind='design_change'); self.finish(lead); self.evaluate()
        p=self.s.get(self.pid)
        self.assertEqual(p['stage'],'design')
        self.assertFalse(p['approvals']['requirements']['stale'])
        self.assertTrue(all(p['approvals'][g]['stale'] for g in ['design','task-plan','validate','release']))
        with self.assertRaises(ValueError): self.s.advance(self.pid)
        impact=claim(self.s,self.pid); self.assertEqual(impact['agent'],'change-impact-agent')
        self.finish(impact); self.evaluate()
        architect=claim(self.s,self.pid); self.assertEqual(architect['agent'],'architect-agent')
        self.finish(architect); self.evaluate()
        review=claim(self.s,self.pid); self.assertEqual(review['agent'],'architecture-review-agent')
        self.finish(review); self.evaluate()
        with self.assertRaises(ValueError): self.s.advance(self.pid)
        with self.assertRaisesRegex(ValueError, 'Stage jobs are incomplete'):
            self.s.approve(self.pid,'design','Accept revised architecture')
        writer = claim(self.s,self.pid)
        self.assertTrue(writer['technical_spec'])
        self.finish(writer, body=SPEC)
        self.evaluate()
        self.s.approve(self.pid,'design','Accept revised architecture')
        self.s.artifact(self.pid, 'contract', 'Design', 'Settled revenue v2', 'architect-agent', 'design')
        with self.assertRaisesRegex(ValueError, 'current technical specification'):
            self.s.approve(self.pid,'design','Try the outdated specification')
        revised_writer = claim(self.s,self.pid)
        self.assertEqual(revised_writer['id'], writer['id'])
        self.assertIn(('contract', 2), [(ref['artifact_id'], ref['version']) for ref in revised_writer['spec_sources']])
        self.finish(revised_writer, body=SPEC)
        self.evaluate()
        decision = self.s.approve(self.pid,'design','Accept the revised specification')
        self.assertEqual(decision['technical_spec'], {'artifact_id': writer['id'], 'version': 2})
        self.s.advance(self.pid)
        self.assertEqual(self.s.get(self.pid)['stage'],'task-plan')

    def test_denied_routes_evidence_and_depth(self):
        lead=claim(self.s,self.pid)
        with self.assertRaises(ValueError): self.ask(lead,'metadata-discovery-agent')
        with self.assertRaises(ValueError): self.ask(lead,'evaluation-agent')
        with self.assertRaises(ValueError):
            tool_call(self.s,self.pid,lead['id'],lead['lease'],'request_handoff',dict(target='architect-agent',kind='consultation',task='Question',artifact_ids=['missing']))
        with self.s.edit(self.pid) as p:
            next(j for j in p['jobs'] if j['id']==lead['id'])['handoff_depth']=4
        with self.assertRaises(ValueError): self.ask(lead)

    def test_nested_consultation_waits_for_inner_response(self):
        lead=claim(self.s,self.pid); self.ask(lead); self.finish(lead); self.evaluate()
        architect=claim(self.s,self.pid)
        self.ask(architect,'change-impact-agent'); self.finish(architect); self.evaluate()
        impact=claim(self.s,self.pid); self.assertEqual(impact['agent'],'change-impact-agent')
        self.finish(impact); self.evaluate()
        architect_reply=claim(self.s,self.pid); self.assertEqual(architect_reply['agent'],'architect-agent')
        self.finish(architect_reply); self.evaluate()
        lead_reply=claim(self.s,self.pid); self.assertEqual(lead_reply['agent'],'development-lead-agent')

    def test_hierarchy_and_profiles(self):
        self.assertEqual(AGENTS['sql-builder-agent']['parent'],'development-lead-agent')
        self.assertEqual(AGENTS['metadata-discovery-agent']['parent'],'discovery-lead-agent')
        self.assertEqual(AGENTS['change-impact-agent']['parent'],'architect-agent')
        for profile in WORKFLOW['profiles'].values():
            self.assertLess(profile['design'].index('change-impact-agent'),profile['design'].index('architect-agent'))
            self.assertEqual(profile['build'][0],'development-lead-agent')
            self.assertEqual(profile['validate'][-3],'testing-lead-agent')

    def test_failed_target_blocks_return_and_approval_after_restart(self):
        lead=claim(self.s,self.pid); self.ask(lead); self.finish(lead); self.evaluate()
        target=claim(self.s,self.pid)
        with self.s.edit(self.pid) as p:
            next(j for j in p['jobs'] if j['id']==target['id']).update(status='failed',lease=None)
        restarted=Store(self.tmp.name)
        from ade.runtime import drive
        self.assertEqual(drive(restarted,self.pid)['reason'],'job_needs_attention')
        with self.assertRaises(ValueError): restarted.advance(self.pid)

    def test_specialist_cannot_revise_architecture_directly(self):
        with self.s.edit(self.pid) as p:
            for j in p['jobs']: j['status']='complete'
            add_job(p,'sql-builder-agent','build','Implement SQL')
        builder=claim(self.s,self.pid)
        with self.assertRaises(ValueError): self.ask(builder,kind='design_change')
        with self.assertRaises(ValueError): self.ask(builder)
        self.ask(builder,'development-lead-agent')

    def test_evidence_uses_requested_version_after_artifact_changes(self):
        lead = claim(self.s, self.pid)
        self.ask(lead)
        self.finish(lead)
        self.evaluate()
        architect = claim(self.s, self.pid)
        self.s.artifact(self.pid, 'contract', 'Design', 'Revised contract', 'architect-agent', 'design')
        evidence = packet(self.s, self.pid, architect)['context']['handoff_evidence']
        self.assertEqual(evidence[0]['version'], 1)
        self.assertEqual(evidence[0]['body'], 'Settled revenue v1')

    def test_design_change_retires_old_consultations_and_verdicts(self):
        lead = claim(self.s, self.pid)
        self.ask(lead)
        self.finish(lead)
        self.evaluate()
        architect = claim(self.s, self.pid)
        self.ask(architect, kind='design_change')
        self.finish(architect)
        self.evaluate()
        # Another upstream edit during replanning must not revive old verdicts.
        self.s.artifact(self.pid, 'contract', 'Design', 'Revised contract', 'architect-agent', 'design')
        state = self.s.get(self.pid)
        build = [job for job in state['jobs'] if job['stage'] == 'build']
        self.assertTrue(all(job['status'] == 'queued' for job in build))
        self.assertFalse(any(job.get('subject') or job.get('handoff') for job in build))
        self.assertIn(architect['id'], {job['id'] for job in state['archived_jobs']})
        self.assertIn(lead['id'], {job['id'] for job in build})

    def test_routine_validation_fix_returns_to_testing(self):
        with self.s.edit(self.pid) as p:
            p['stage'] = 'validate'
            add_job(p, 'testing-lead-agent', 'validate', 'Review duplicate keys')
        expected = ['testing-lead-agent', 'development-lead-agent', 'sql-builder-agent',
                    'development-lead-agent', 'sql-review-agent', 'development-lead-agent',
                    'testing-lead-agent']
        targets = ['development-lead-agent', 'sql-builder-agent', None, 'sql-review-agent',
                   None, None, None]
        for role, target in zip(expected, targets):
            job = claim(self.s, self.pid)
            self.assertEqual(job['agent'], role)
            if target:
                self.ask(job, target)
            self.finish(job)
            self.evaluate()
        self.assertEqual(self.s.get(self.pid)['stage'], 'validate')
        self.s.approve(self.pid, 'validate', 'Accept reviewed repair')

    def test_planners_and_specialists_route_through_assigned_leads(self):
        from ade.orchestration import allowed
        discovery = {name for name, role in AGENTS.items()
                     if role['parent'] == 'discovery-lead-agent'}
        self.assertEqual(discovery, {f'{domain}-discovery-agent' for domain in
                                    ('code', 'metadata', 'business', 'environment')})
        for name in ('task-planner-agent', 'workflow-planner-agent'):
            self.assertEqual(AGENTS[name]['parent'], 'development-lead-agent')
            self.assertTrue(allowed(name, 'development-lead-agent'))
            self.assertFalse(allowed(name, 'architect-agent'))
        for profile in WORKFLOW['profiles'].values():
            self.assertEqual(profile['requirements'][-3:], ['workflow-planner-agent',
                             'development-lead-agent', 'coordinator-agent'])
            self.assertEqual(profile['task-plan'], ['development-lead-agent',
                             'task-planner-agent', 'development-lead-agent'])
            for role in profile['build']:
                if role.endswith(('-builder-agent', '-review-agent')):
                    self.assertEqual(AGENTS[role]['parent'], 'development-lead-agent')
            for role in profile['validate']:
                if role.endswith(('-validation-agent', '-testing-agent')):
                    self.assertEqual(AGENTS[role]['parent'], 'testing-lead-agent')

    def test_testing_escalates_contract_change_via_development(self):
        with self.s.edit(self.pid) as p:
            p['stage'] = 'validate'
            add_job(p, 'testing-lead-agent', 'validate', 'Investigate contract drift')
        testing = claim(self.s, self.pid)
        with self.assertRaises(ValueError):
            self.ask(testing, kind='design_change')
        self.ask(testing, 'development-lead-agent')
        self.finish(testing)
        self.evaluate()
        development = claim(self.s, self.pid)
        self.assertEqual(development['agent'], 'development-lead-agent')
        self.ask(development, kind='design_change')
        self.finish(development)
        self.evaluate()
        self.assertEqual(self.s.get(self.pid)['stage'], 'design')
        self.assertEqual(claim(self.s, self.pid)['agent'], 'change-impact-agent')
