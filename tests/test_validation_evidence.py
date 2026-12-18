import unittest
from tempfile import TemporaryDirectory

from ade.publish_checks import publication_suite
from ade.service import Service
from ade.store import Conflict, Store
from ade.tools import Broker


class PublicationChecks(unittest.TestCase):
    def test_fixture_detects_each_regression(self):
        self.assertEqual(publication_suite()['status'], 'passed')
        for defect, assertion in [
            ('premature-signature', 'same definition publishes on the first passing run'),
            ('split-rebuild', 'run 3: consumer visibility during rebuild'),
            ('false-success', 'failed rebuild preserves the prior result and records no publication'),
        ]:
            with self.subTest(defect=defect):
                self.assertIn(assertion, [c['check'] for c in publication_suite(defect=defect)['checks']
                                         if not c['passed']])

    def test_publication_fixture_has_scoped_tools(self):
        with TemporaryDirectory() as home:
            store = Store(home)
            pid = store.create('Synthetic example')['id']
            for role, allowed in [('artifact-writer-agent', False), ('recovery-validation-agent', True)]:
                broker = Broker(store, pid, {'id': 'fixture', 'agent': role})
                if allowed:
                    self.assertEqual(broker.call('run_publication_suite', {})['status'], 'passed')
                else:
                    with self.assertRaisesRegex(Conflict, 'Tool not allowed'):
                        broker.call('run_publication_suite', {})


class ValidationGateTests(unittest.TestCase):
    def setUp(self):
        home = self.enterContext(TemporaryDirectory())
        self.store = Store(home)
        self.service = Service(self.store)
        self.pid = self.store.create('Repair a publication pipeline')['id']
        self.check = self.call('require_validation', kind='write_path', paths=['models/build.sql'],
                               scenario='Replay the gated build', expected='Two orders totaling $120',
                               environment='isolated warehouse')
        with self.store.edit(self.pid) as state:
            state['stage'] = 'validate'

    def call(self, action, **fields):
        return self.service.call(dict(action=action, project_id=self.pid, **fields))

    def publish(self, content):
        self.store.artifact(self.pid, 'sql', 'Build SQL', content, 'sql-builder-agent', 'build')
        with self.store.edit(self.pid) as state:
            state['artifacts']['sql']['workspace_path'] = 'models/build.sql'
            state['stage'] = 'validate'

    def status(self):
        return self.call('get')['validation_requirements'][0]

    def record(self, inputs, *, status='passed', environment='isolated warehouse'):
        return self.call('record_validation', check_id=self.check['id'], inputs=inputs, status=status,
                         environment=environment, observed='Two orders totaling $120',
                         reference='CI recovery job 421')

    def approve(self):
        return self.call('approve', stage='validate', quote='Reviewed the exact replay report.')

    def test_missing_wrong_environment_and_stale_evidence_block_the_gate(self):
        self.assertEqual(self.status()['status'], 'waiting_for_files')
        with self.assertRaisesRegex(Conflict, 'missing'):
            self.record([])
        self.publish('select 120')
        inputs = self.status()['inputs']
        with self.assertRaisesRegex(Conflict, 'required environment'):
            self.record(inputs, environment='SQLite fixture')
        self.record(inputs, status='blocked')
        with self.assertRaisesRegex(Conflict, 'Required validation'):
            self.approve()
        self.record(inputs)
        self.approve()
        self.call('advance')
        self.publish('select 125')
        self.assertEqual(self.status()['status'], 'stale')
        self.assertTrue(self.call('get')['approvals']['validate']['stale'])
        with self.assertRaisesRegex(Conflict, 'changed'):
            self.record(inputs)
        with self.assertRaisesRegex(Conflict, 'Required validation'):
            self.approve()
        self.record(self.status()['inputs'])
        self.approve()

    def test_new_evidence_after_approval_reopens_validation(self):
        self.publish('select 120')
        self.record(self.status()['inputs'])
        self.approve()
        self.call('advance')
        self.record(self.status()['inputs'], status='failed')
        self.assertEqual(self.call('get')['stage'], 'validate')
        self.assertTrue(self.call('get')['approvals']['validate']['stale'])
