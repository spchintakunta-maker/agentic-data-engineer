"""Independent reader checks for a bundled SQLite publication example."""
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def publication_suite(*, defect=None):
    """Run a fixed synthetic sequence. Defect variants verify the check's sensitivity."""
    checks = []

    def observe(name, expected, actual):
        checks.append({'check': name, 'expected': expected, 'actual': actual, 'passed': expected == actual})

    with TemporaryDirectory() as directory, closing(sqlite3.connect(Path(directory) / 'fixture.db')) as writer:
        writer.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE published (total INTEGER NOT NULL, version INTEGER NOT NULL);
            CREATE TABLE state (id INTEGER PRIMARY KEY, status TEXT NOT NULL, version INTEGER);
            CREATE TABLE applied_definitions (signature TEXT PRIMARY KEY, version INTEGER NOT NULL);
        """)
        with closing(sqlite3.connect(Path(directory) / 'fixture.db')) as reader:
            def snapshot():
                return [list(row) for row in reader.execute('SELECT total, version FROM published')]

            def record(run, status, version):
                writer.execute('INSERT OR REPLACE INTO state VALUES (?, ?, ?)', (run, status, version))

            def state(run):
                return list(reader.execute('SELECT status, version FROM state WHERE id=?', (run,)).fetchone())

            def publish(run, version, total, *, fail_at=None):
                previous = snapshot()
                record(run, 'running', None)
                writer.commit()
                try:
                    with writer:
                        writer.execute('DELETE FROM published')
                        if defect == 'split-rebuild':
                            writer.commit()
                        observe(f'run {run}: consumer visibility during rebuild', previous, snapshot())
                        if fail_at in ('rebuild', 'recorder'):
                            raise RuntimeError('Injected write failure')
                        writer.execute('INSERT INTO published VALUES (?, ?)', (total, version))
                        writer.execute('INSERT OR REPLACE INTO applied_definitions VALUES (?, ?)',
                                       (f'orders-{version}', version))
                        record(run, 'published', version)
                except RuntimeError:
                    if fail_at == 'recorder':
                        try:
                            with writer:
                                writer.execute('INSERT INTO state VALUES (?, NULL, NULL)', (run,))
                        except sqlite3.IntegrityError:
                            return 'recording_failed'
                    with writer:
                        record(run, 'published' if defect == 'false-success' else 'failed',
                               version if defect == 'false-success' else None)
                    return 'failed'
                return 'published'

            with writer:
                record(1, 'gated', None)
                if defect == 'premature-signature':
                    writer.execute('INSERT INTO applied_definitions VALUES (?, ?)', ('orders-1', 1))
            observe('gated run leaves nothing published', [[], ['gated', None]], [snapshot(), state(1)])
            if not reader.execute('SELECT version FROM applied_definitions WHERE signature=?',
                                  ('orders-1',)).fetchone():
                publish(2, 1, 120)
            observe('same definition publishes on the first passing run', [[120, 1]], snapshot())
            if not snapshot():
                return report(checks)
            observe('successful run records the version that readers see',
                    [[[120, 1]], ['published', 1]], [snapshot(), state(2)])
            observe('rebuild failure is reported', 'failed', publish(3, 2, 125, fail_at='rebuild'))
            observe('failed rebuild preserves the prior result and records no publication',
                    [[[120, 1]], ['failed', None]], [snapshot(), state(3)])
            observe('state recorder failure is observable', 'recording_failed', publish(4, 2, 125, fail_at='recorder'))
            observe('recorder failure preserves output and leaves the run unresolved',
                    [[[120, 1]], ['running', None]], [snapshot(), state(4)])
            publish(5, 2, 125)
            observe('recovery publishes the new version and reconciles the run state',
                    [[[125, 2]], ['published', 2]], [snapshot(), state(5)])
    return report(checks)


def report(checks):
    return {'status': 'passed' if all(check['passed'] for check in checks) else 'failed',
            'scope': 'Bundled synthetic SQLite publication example', 'checks': checks}
