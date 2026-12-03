import tempfile
import unittest

from ade.runtime import claim, completion, packet, tool_call
from ade.service import Service
from ade.store import Store


class AttemptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Store(tmp.name)
        self.pid = self.store.create('Clarify orders', 'config', evaluation_policy='always')['id']

    def finish(self, job, **extras):
        report = dict(summary='Reviewed orders', artifact='Order contract', status='complete',
                      evidence=[], questions=[], feedback_responses=[])
        return completion(self.store, self.pid, job['id'], job['lease'], report | extras)

    def record(self, job):
        return Service(self.store).call(dict(action='attempt', project_id=self.pid,
                                             attempt_id=job['attempt_id']))

    def test_answer_decision_evaluation_and_human_endorsement(self):
        first = claim(self.store, self.pid)
        packet(self.store, self.pid, first)
        q = tool_call(self.store, self.pid, first['id'], first['lease'], 'ask_question',
                      dict(text='Subtract refunds?', options=['Yes', 'No'], recommended='Yes'))
        self.assertEqual(self.finish(first)['status'], 'blocked')
        self.store.answer(self.pid, q['id'], 'Yes')
        second = claim(self.store, self.pid)
        self.assertEqual(second['id'], first['id'])
        packet(self.store, self.pid, second)
        choice = dict(choice='Subtract refunds', reason='Owner confirmed net revenue',
                      answer_ids=[q['id']], artifacts=[dict(artifact_id=first['id'], version=1)])
        for invalid in [dict(answer_ids=['unknown']), dict(artifacts=[dict(artifact_id=first['id'],version=9)])]:
            with self.assertRaises(ValueError):
                self.finish(second, decisions=[choice | invalid])
        self.finish(second, decisions=[choice], artifact='Updated contract')
        evaluator = claim(self.store, self.pid)
        subject = packet(self.store, self.pid, evaluator)['context']['evaluation_subject']
        self.assertEqual(subject['tool_evidence'], [])
        self.assertEqual(subject['attempt']['answers_supplied'][0]['answer'], 'Yes')
        self.finish(evaluator, verdict='pass', findings=[])
        self.assertEqual(self.record(first)['questions_asked'][0]['id'], q['id'])
        self.assertEqual(self.record(first)['answers_supplied'], [])
        trace = self.record(second)
        self.assertEqual(trace['decisions'][0]['answer_ids'], [q['id']])
        self.assertEqual(trace['evaluation']['attempt_id'], evaluator['attempt_id'])
        self.assertEqual(trace['version'], 2)
        with self.store.edit(self.pid) as project:
            for job in project['jobs']:
                job['status'] = 'complete'
        with self.assertRaises(ValueError):
            self.store.approve(self.pid, 'requirements', 'OK', [first['attempt_id']])
        self.store.approve(self.pid, 'requirements', 'Accept net revenue', [second['attempt_id']])
        self.assertEqual(self.record(second)['approvals'][0]['quote'], 'Accept net revenue')

    def test_question_provenance_and_recovery(self):
        job = claim(self.store, self.pid)
        question = dict(text='Count retries?', options=['Yes', 'No'], recommended='No')
        with self.assertRaises(ValueError):
            self.finish(job, questions=[question | dict(owner='human', answer='Yes')])
        self.finish(job, questions=[question])
        stored = self.record(job)['questions_asked'][0]
        self.assertEqual(stored['owner'], job['agent'])
        self.store.answer(self.pid, stored['id'], 'No')
        retry = claim(self.store, self.pid)
        self.store.control(self.pid, 'pause')
        self.store.control(self.pid, 'recover')
        self.assertEqual(self.record(retry)['status'], 'recovered')
        self.store.control(self.pid, 'resume')
        resumed = claim(self.store, self.pid)
        self.assertNotEqual(resumed['attempt_id'], retry['attempt_id'])
