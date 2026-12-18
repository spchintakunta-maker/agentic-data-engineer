"""Run the ADE approval path against a real synthetic orders database."""
import sqlite3
import unittest
from contextlib import closing
from tempfile import TemporaryDirectory

from ade.service import Service
from ade.store import Conflict, Store
from tests.design_fixture import SPEC

MODEL = 'models/orders.sql'
APPEND = 'INSERT INTO orders(id, amount) SELECT id, amount FROM delivery;'
UPSERT = 'INSERT OR REPLACE INTO orders(key, id, amount) SELECT id, id, amount FROM delivery;'
ITEMS = [
    {'id': 'OUT-1', 'kind': 'outcome', 'description': 'Load both deliveries at one row per order',
     'expected': 'Orders 1010 and 1042 total $120'},
    {'id': 'RISK-1', 'kind': 'risk', 'description': 'Retry duplicates an order',
     'expected': 'Retrying the second delivery preserves both rows and $120'},
    {'id': 'RISK-2', 'kind': 'risk', 'description': 'A partial write leaks to readers',
     'expected': 'A separate reader sees the previous committed orders during rollback'},
]
BASELINE = {'rows': [[1010, 80], [1042, 40]], 'revenue': 120}


def assign(agent, stage, key=None, depends_on=None):
    return dict(key=key or agent, agent=agent+'-agent', stage=stage, task='Orders replay '+agent,
                acceptance='Compare independently expected order IDs, amounts and total',
                depends_on=depends_on or [])


def scenario(ident, items, trigger):
    return dict(id=f'E2E-{ident}', expected=items, owner='testing-lead-agent', paths=[MODEL],
                initial_state='Fresh SQLite database with one durable table and two source deliveries',
                trigger=trigger, verifier='Compare the reader snapshot against the two source orders',
                environment='Isolated SQLite orders replay')


def replay(sql, inject_failure=False):
    """Read from a second connection at the transaction and delivery boundaries."""
    with TemporaryDirectory() as directory, closing(sqlite3.connect(directory+'/orders.db')) as writer, \
            closing(sqlite3.connect(directory+'/orders.db')) as reader:
        writer.executescript('''
            PRAGMA journal_mode=WAL;
            CREATE TABLE orders (key INTEGER PRIMARY KEY, id INTEGER, amount INTEGER);
            CREATE TABLE delivery (id INTEGER, amount INTEGER);
        ''')

        def load(delivery):
            writer.execute('DELETE FROM delivery')
            writer.execute('INSERT INTO delivery VALUES (?, ?)', delivery)
            writer.execute(sql)

        def read():
            return {'rows': [list(row) for row in reader.execute('SELECT id, amount FROM orders ORDER BY id')],
                    'revenue': reader.execute('SELECT SUM(amount) FROM orders').fetchone()[0]}

        for delivery in [(1010, 80), (1042, 40)]:
            with writer:
                load(delivery)
        baseline = read()
        with writer:
            load((1042, 40))
        results = {'OUT-1': baseline, 'RISK-1': read()}
        if inject_failure:
            with writer:
                load((1042, 999))
                intermediate = read()
                writer.rollback()
            results['RISK-2'] = {'during': intermediate, 'after': read()}
        return results


class AcceptanceJourney(unittest.TestCase):
    def setUp(self):
        self.service = Service(Store(self.enterContext(TemporaryDirectory())))
        self.pid = self.service.call(dict(action='create', goal='Load orders and safely retry a delivery',
                                          require_e2e=True))['id']

    def call(self, action, **fields):
        return self.service.call(dict(action=action, project_id=self.pid, **fields))

    def claim(self, agent):
        packet = self.call('handoff')
        self.assertEqual(packet['agent'], agent+'-agent')
        return packet

    def complete(self, packet, **fields):
        return self.call('complete', job_id=packet['job_id'], lease=packet['lease'],
                         result=dict(summary='Orders work', artifact=packet['context']['task'],
                                     status='complete', evidence=[], questions=[], feedback_responses=[]) | fields)

    def finish(self, agent, **fields):
        return self.complete(self.claim(agent), **fields)

    def approve(self, stage):
        return self.call('approve', stage=stage, quote='Reviewed the exact requirements and evidence.')

    def next_stage(self, stage):
        self.assertEqual(self.call('advance')['stage'], stage)

    def tool(self, packet, name, **arguments):
        return self.call('tool', job_id=packet['job_id'], lease=packet['lease'], name=name, arguments=arguments)

    def matrix(self):
        return self.call('get')['end_to_end_coverage']

    def evidence(self, row, observed=None, **options):
        return self.call('record_acceptance', **(dict(scenario_id=row['id'], scope=row['scope'],
                         inputs=row['inputs'], observations=observed, reference='Local synthetic orders run',
                         environment=row['environment']) | options))

    def start_to_plan(self):
        coordinator = self.claim('coordinator')
        with self.assertRaisesRegex(Conflict, 'Only the assigned'):
            self.complete(coordinator, coverage_items=ITEMS)
        self.complete(coordinator, assignments=[assign('requirements','requirements'), assign('architect','design'),
                                                assign('development-lead','task-plan')])
        intake = self.claim('requirements')
        self.assertIn('coverage_items', intake['completion_contract'])
        with self.assertRaisesRegex(Conflict, 'one plausible failure'):
            self.complete(intake, coverage_items=ITEMS[:1])
        self.complete(intake, coverage_items=ITEMS, request_evaluation=True)
        self.assertFalse(self.matrix()['requirements_ready'])
        self.finish('evaluation', verdict='pass', findings=[])
        self.approve('requirements')
        self.next_stage('discover')
        self.finish('coordinator')
        self.next_stage('design')
        self.finish('architect', assignments=[assign('change-impact','design'),
                                                assign('architect','design', 'final', ['change-impact'])])
        self.finish('change-impact')
        self.finish('architect')
        with self.assertRaisesRegex(Conflict, 'Stage jobs are incomplete'):
            self.approve('design')
        writer = self.claim('documentation-writer')
        self.assertTrue(writer['context']['technical_spec']['sources'])
        with self.assertRaisesRegex(Conflict, 'Technical specification needs content'):
            self.complete(writer, artifact='## Review summary\nA design note.')
        job = self.complete(writer, artifact=SPEC)
        decision = self.approve('design')
        self.assertEqual(decision['technical_spec'], {'artifact_id': job['artifact'], 'version': 1})
        self.next_stage('task-plan')
        self.finish('development-lead', assignments=[assign('task-planner','task-plan')])

    def test_outcomes_risks_and_current_evidence_control_the_entire_release(self):
        self.start_to_plan()
        planner = self.claim('task-planner')
        self.assertEqual([i['id'] for i in planner['context']['end_to_end_coverage']['items']],
                         ['OUT-1','RISK-1','RISK-2'])
        happy = scenario(1, {'OUT-1': BASELINE}, 'Load both orders')
        retry = scenario(2, {'RISK-1': BASELINE}, 'Retry the second delivery in the same database')
        failure = scenario(3, {'RISK-2': {'during': BASELINE, 'after': BASELINE}},
                           'Roll back a partial write and inspect a separate reader before and after')
        build = [assign('sql-builder','build'), assign('sql-review','build', depends_on=['sql-builder'])]
        self.complete(planner, coverage_scenarios=[happy, retry], assignments=build)
        with self.assertRaisesRegex(Conflict, 'RISK-2'):
            self.approve('task-plan')

        self.call('queue', agent='task-planner-agent', task='Add the partial-write scenario')
        self.finish('task-planner', coverage_scenarios=[happy, retry, failure])
        self.approve('task-plan')
        self.next_stage('build')
        missing = self.matrix()['scenarios'][0]
        with self.assertRaisesRegex(Conflict, 'inputs changed or are missing'):
            self.evidence(missing, {'OUT-1': BASELINE})

        builder = self.claim('sql-builder')
        broken_ref = self.tool(builder, 'write_workspace', path=MODEL, text=APPEND)
        self.complete(builder)
        first, replay_check, _ = self.matrix()['scenarios']
        self.assertEqual(self.evidence(first, {'OUT-1': replay(APPEND)['OUT-1']})['status'], 'passed')
        observed = {'RISK-1': replay(APPEND)['RISK-1']}
        self.assertEqual(observed['RISK-1']['revenue'], 160)
        with self.assertRaisesRegex(Conflict, 'observed JSON value'):
            self.evidence(replay_check, {})
        failed = self.evidence(replay_check, observed)
        self.assertEqual(failed['status'], 'failed')

        tester = self.claim('testing-lead')
        self.tool(tester, 'request_handoff', target='development-lead-agent', kind='consultation',
                  task='Retry duplicated order 1042.', artifact_ids=[broken_ref['artifact_id']])
        self.complete(tester, validation_outcome='needs_fix', evidence=failed['checks'])
        self.finish('development-lead')
        self.finish('testing-lead')
        reviewer = self.claim('sql-review')
        self.complete(reviewer, request_changes=dict(job_id=builder['job_id'], version=1, reason='Key retries by order ID.'))

        builder = self.claim('sql-builder')
        revised = self.tool(builder, 'write_workspace', path=MODEL, text=UPSERT)
        self.complete(builder, artifact='Publish the keyed insert')
        self.assertEqual(revised['version'], 2)
        self.assertEqual(self.matrix()['scenarios'][0]['status'], 'stale')
        with self.assertRaisesRegex(Conflict, 'inputs changed'):
            self.evidence(replay_check, {'RISK-1': BASELINE})

        tester = self.claim('testing-lead')
        pinned = next(iter(tester['context']['validation_inputs'].values()))['files'][0]
        actual_sql = self.tool(tester,'read_artifact', artifact_id=pinned['artifact_id'], version=pinned['version'])['body']
        results = replay(actual_sql, inject_failure=True)
        self.complete(tester, validation_outcome='passed', evidence=[results], artifact='Keyed replay validated')
        self.finish('development-lead')
        self.finish('testing-lead')
        self.finish('sql-review', artifact='Reviewed keyed replay')
        self.finish('development-lead')
        self.finish('testing-lead')
        self.next_stage('validate')
        with self.assertRaisesRegex(Conflict, 'E2E-1, E2E-2, E2E-3'):
            self.approve('validate')
        with self.assertRaisesRegex(Conflict, 'E2E-1, E2E-2, E2E-3'):
            self.call('advance')

        for row in self.matrix()['scenarios']:
            values = {ident:results[ident] for ident in row['expected']}
            with self.assertRaisesRegex(Conflict, 'required environment'):
                self.evidence(row, values, environment='Wrong environment')
            self.assertEqual(self.evidence(row, values)['status'], 'passed')

        self.approve('validate')
        self.next_stage('release')
        final_case = self.matrix()['scenarios'][-1]
        self.evidence(final_case, blocked_reason='Execution environment unavailable for the final rerun.')
        self.assertEqual(self.call('get')['stage'], 'validate')
        with self.assertRaisesRegex(Conflict, 'E2E-3'):
            self.approve('validate')
        self.evidence(final_case, {'RISK-2': results['RISK-2']})
        self.approve('validate')
        self.next_stage('release')
        self.finish('coordinator', artifact='Release summary links to replay and failure evidence')
        self.approve('release')
        self.next_stage('retro')
        self.finish('retro')
        self.assertEqual(self.call('advance')['status'], 'done')
        self.assertEqual([row['status'] for row in self.matrix()['scenarios']], ['passed']*3)

    def test_exclusion_is_a_human_decision_and_expires_when_the_item_changes(self):
        self.start_to_plan()
        with self.assertRaisesRegex(Conflict, 'at least one outcome'):
            self.call('acceptance_disposition', item_id='OUT-1', excluded=True, reason='Remove the only outcome')
        self.call('acceptance_disposition', item_id='RISK-2', excluded=True,
                  reason='This exercise does not publish to a live consumer.')
        self.assertEqual(self.call('get')['stage'], 'requirements')
        self.assertTrue(self.matrix()['items'][2]['exclusion'])
        self.call('revise_acceptance', reason='This now serves a live consumer')
        updated = ITEMS[:2] + [{**ITEMS[2], 'description': 'Live readers can see a partial write'}]
        self.finish('requirements', coverage_items=updated, artifact='Updated reader contract')
        self.assertIsNone(self.matrix()['items'][2]['exclusion'])
