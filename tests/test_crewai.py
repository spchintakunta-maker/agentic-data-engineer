import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ade.runtime import Provider, run_next
from ade.store import Store


@unittest.skipUnless(importlib.util.find_spec('crewai'), 'install the crewai extra')
class CrewRuntimeTests(unittest.TestCase):
    def test_framework_uses_scoped_tool_and_records_completion(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {
            'CREWAI_STORAGE_DIR': directory, 'CREWAI_DISABLE_TELEMETRY': 'true',
            'ADE_RUNNER': 'crewai', 'ADE_PROVIDER': 'openai-compatible',
            'ADE_ENDPOINT': 'http://127.0.0.1:4000/v1/chat/completions', 'ADE_MODEL': 'fixture',
        }):
            store = Store(directory)
            pid = store.create('Document a synthetic orders pipeline')['id']
            result = dict(status='complete', summary='Checked artifacts', artifact='Fixture report',
                          questions=[], evidence=[], feedback_responses=[])
            replies = [
                'Thought: Inspect artifacts.\nAction: ade_tool\nAction Input: ' +
                json.dumps({'name':'list_artifacts', 'arguments_json':'{}'}),
                'Thought: Ready.\nFinal Answer: ' + json.dumps(result),
            ]
            with patch('crewai_core.token_manager.TokenManager._get_secure_storage_path', return_value=Path(directory)), \
                 patch.object(Provider, 'send', side_effect=[(s, [], {}, {}) for s in replies]):
                job = run_next(store, pid)
            self.assertEqual(job['completion'], result)
            events = store.get(pid)['events']
            self.assertTrue(any(e['type']=='tool_result' and e.get('tool')=='list_artifacts' for e in events))
