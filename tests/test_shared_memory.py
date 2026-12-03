import tempfile
import unittest

from ade.runtime import claim, packet, tool_call
from ade.service import Service
from ade.store import Store


class SharedMemoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s = Store(tmp.name)
        self.call = Service(self.s).call
        self.a = self.s.create('Refunds')['id']
        self.b = self.s.create('Orders')['id']
        self.role = 'coordinator-agent'

    def test_shared_preferences_and_isolated_answers(self):
        q = self.s.question(self.a, 'Include refunds?')
        self.s.answer(self.a, q['id'], 'Exclude refunds')
        pref = self.call(dict(action='preference_save', text='Use short summaries', scope='all'))
        self.assertEqual(self.s.memory(self.b,self.role)['project'], [])
        job = claim(self.s, self.b)
        issued = packet(self.s, self.b, job)
        self.assertEqual(issued['context']['memory']['preferences'], [pref])
        self.assertEqual(issued['context']['questions'], [])
        edit = dict(pref, action='preference_save', project=self.a, scope='sql-builder-agent')
        self.call(edit)
        with self.assertRaises(ValueError):
            self.call(edit)
        self.assertFalse(self.s.memory(self.b,self.role)['preferences'])
        self.assertFalse(self.s.memory(self.a,self.role)['preferences'])
        self.assertTrue(self.s.memory(self.a,'sql-builder-agent')['preferences'])
        self.assertEqual(tool_call(self.s,self.b,job['id'],job['lease'],'read_memory',{})['preferences'], [pref])
        self.assertEqual(self.s.get(self.b)['attempts'][job['attempt_id']]['shared_memory']['preferences'], [pref])
        for action in ('preference_save','lesson_update','shared_settings'):
            with self.assertRaises(ValueError):
                tool_call(self.s,self.b,job['id'],job['lease'],action,{})

    def test_preference_matches_selected_projects_and_agents(self):
        other = self.s.create('Unrelated')['id']
        request = dict(action='preference_save', title='SQL style', text='Use explicit joins',
                       projects=[self.a, self.b], agents=['sql-builder-agent', 'sql-review-agent'])
        pref = self.call(request)
        for project in request['projects']:
            for role in request['agents']:
                self.assertEqual(self.s.memory(project, role)['preferences'], [pref])
        self.assertFalse(self.s.memory(other, 'sql-builder-agent')['preferences'])
        self.assertFalse(self.s.memory(self.a, self.role)['preferences'])
        for change in (dict(projects=['missing']), dict(agents=['unknown']), dict(title=' ')):
            with self.assertRaises(ValueError):
                self.call({**request, **change})
        all_scopes = self.call(dict(request, id=pref['id'], version=1, projects=[], agents=[]))
        self.assertEqual(self.s.memory(other, self.role)['preferences'], [all_scopes])

    def test_delete_preference_checks_version_and_preserves_history(self):
        request = dict(action='preference_save', text='Use explicit joins', scope='all')
        original = self.call(request)
        job = claim(self.s, self.a)
        packet(self.s, self.a, job)
        updated = self.call(dict(original, action='preference_save', text='Qualify columns'))
        delete = dict(action='preference_delete', id=original['id'], version=original['version'])
        with self.assertRaises(ValueError):
            self.call(delete)
        self.assertEqual(self.s.memory(self.a, self.role)['preferences'], [updated])
        self.call(dict(delete, version=updated['version']))
        self.assertEqual(self.call({'action':'shared_settings'})['preferences'], [])
        self.assertEqual(self.s.memory(self.a, self.role)['preferences'], [])
        self.assertEqual(self.s.get(self.a)['attempts'][job['attempt_id']]['shared_memory']['preferences'], [original])

    def test_lesson_lifecycle_and_scopes(self):
        item = self.s.propose_lesson(self.a,'Replay the batch','all','Fixture A','Append-only logs')
        self.assertEqual(self.call({'action':'shared_settings'})['lessons'], [item])
        edit = dict(item, action='lesson_update', status='approve', reason='Verified', text='Replay twice')
        approved = self.call(edit)
        self.assertEqual(self.s.memory(self.b,self.role)['lessons'], [approved])
        with self.assertRaises(ValueError):
            self.call(edit)
        limited = self.call(dict(edit,version=approved['version'],project=self.a,scope=self.role))
        self.assertEqual(self.s.memory(self.a,self.role)['lessons'], [limited])
        self.assertFalse(self.s.memory(self.b,self.role)['lessons'])
        self.assertFalse(self.s.memory(self.a,'sql-builder-agent')['lessons'])
        with self.assertRaises(ValueError):
            self.call(dict(edit,version=limited['version'],project='missing'))
        self.call(dict(edit,version=limited['version'],status='reject'))
        self.assertFalse(self.s.memory(self.a,self.role)['lessons'])
        self.assertEqual(self.s.shared_settings()['lessons'][0]['evidence'],'Fixture A')
