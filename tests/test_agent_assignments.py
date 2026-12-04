import tempfile
import unittest

from ade.runtime import claim, completion, packet
from ade.store import Store


def assignment(key, agent, stage, *deps):
    return dict(key=key, agent=agent, stage=stage, task='Perform '+key,
                acceptance='Provide evidence for '+key, depends_on=list(deps))


class AgentAssignments(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.s = Store(directory.name)
        self.pid = self.s.create('Build orders', evaluation_policy='always')['id']

    def next(self):
        return claim(self.s, self.pid)

    def finish(self, job, **fields):
        result = dict(summary='Done', artifact='Report '+str(job['attempts']), status='complete',
                      evidence=[], questions=[], feedback_responses=[])
        return completion(self.s, self.pid, job['id'], job['lease'], result | fields)

    def evaluate(self, verdict='pass'):
        evaluator=self.next()
        self.assertEqual(evaluator['agent'], 'evaluation-agent')
        self.finish(evaluator, verdict=verdict, findings=[])

    def test_planner_assigns_and_reviewer_reopens_original_job(self):
        coordinator=self.next()
        self.assertEqual(len(self.s.get(self.pid)['jobs']),1)
        self.finish(coordinator, assignments=[assignment('Plan','development-lead-agent','requirements')])
        self.evaluate('revise')
        self.assertFalse(any(j.get('assigned_by_job') for j in self.s.get(self.pid)['jobs']))
        self.finish(self.next(), assignments=[assignment('Plan','development-lead-agent','requirements')])
        self.evaluate()
        self.finish(self.next(), assignments=[assignment('Tasks','task-planner-agent','task-plan')])
        self.evaluate()
        with self.s.edit(self.pid) as p:
            p['stage']='task-plan'
        planner=self.next()
        tasks=[assignment('Build','sql-builder-agent','build'),assignment('Review','sql-review-agent','build','Build')]
        with self.assertRaises(ValueError):
            self.finish(planner, assignments=[tasks[0],assignment('Review','sql-review-agent','build','unknown')])
        self.finish(planner, assignments=tasks)
        self.evaluate()
        with self.s.edit(self.pid) as p:
            p['stage']='build'  # Isolate the builder/reviewer loop; gate tests cover stage transitions.
        builder=self.next()
        self.assertEqual(packet(self.s,self.pid,builder)['context']['assignment']['acceptance'],'Provide evidence for Build')
        with self.assertRaises(ValueError):
            self.finish(builder, assignments=tasks)
        self.finish(builder)
        self.evaluate()
        reviewer=self.next()
        finding=dict(job_id=builder['id'],version=1,reason='Handle batch replay')
        with self.assertRaises(ValueError):
            self.finish(reviewer,request_changes=finding | {'version':2})
        self.finish(reviewer,request_changes=finding)
        self.evaluate()
        retry=self.next()
        self.assertEqual(retry['id'],builder['id'])
        self.assertNotEqual(retry['attempt_id'],builder['attempt_id'])
        self.assertEqual(retry['revision_request']['reason'],finding['reason'])
        self.finish(retry)
        self.evaluate()
        again=self.next()
        self.assertEqual(again['id'],reviewer['id'])
        self.assertEqual(packet(self.s,self.pid,again)['context']['dependency_results'][0]['version'],2)
        self.finish(again)
        self.evaluate()
        self.assertTrue(all(j['status']=='complete' for j in self.s.get(self.pid)['jobs']))

    def test_bootstrap_routes_and_legacy_replan(self):
        coordinator=self.next()
        with self.assertRaises(ValueError):
            self.finish(coordinator,assignments=[assignment('Skip lead','sql-builder-agent','build')])
        self.assertEqual(len(self.s.get(self.pid)['jobs']),1)
        self.s.control(self.pid,'pause')
        self.s.control(self.pid,'recover')
        with self.s.edit(self.pid) as p:
            del p['scheduling']
        self.s.control(self.pid,'resume')
        legacy=self.next()
        self.assertNotIn('assignment_targets',packet(self.s,self.pid,legacy)['context'])
        self.finish(legacy)
        self.evaluate()
        replanned=self.s.change_profile(self.pid,'config','Switch to agent assignments')
        self.assertEqual([j['agent'] for j in replanned['jobs']], ['coordinator-agent'])
        self.assertTrue(replanned['archived_jobs'])
