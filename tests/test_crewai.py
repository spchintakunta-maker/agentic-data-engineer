import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ade.crew_runner import load_framework
from ade.runtime import Provider, run_next
from ade.store import Store


@unittest.skipUnless(importlib.util.find_spec('crewai'), 'install the crewai extra')
class CrewRuntimeTests(unittest.TestCase):
    def test_framework_uses_scoped_tool_and_records_completion(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {
            'CREWAI_STORAGE_DIR': directory, 'CREWAI_DISABLE_TELEMETRY': 'false',
            'CREWAI_TRACING_ENABLED': 'true',
            'ADE_RUNNER': 'crewai', 'ADE_PROVIDER': 'openai-compatible',
            'ADE_ENDPOINT': 'http://127.0.0.1:4000/v1/chat/completions', 'ADE_MODEL': 'fixture',
        }), patch('crewai_core.token_manager.TokenManager._get_secure_storage_path', return_value=Path(directory)):
            load_framework()
            from crewai.events.listeners.tracing.utils import should_enable_tracing
            from crewai.execution import get_execution_uuid
            from crewai.telemetry.tracing.context import get_trace_session
            from crewai_core.telemetry import Telemetry

            self.assertFalse(should_enable_tracing())
            self.assertTrue(Telemetry._is_telemetry_disabled())
            store = Store(directory)
            pid = store.create('Document a synthetic orders pipeline')['id']
            result = dict(status='complete', summary='Checked artifacts', artifact='Fixture report',
                          questions=[], evidence=[], feedback_responses=[])
            replies = [
                'Thought: Inspect artifacts.\nAction: ade_tool\nAction Input: ' +
                json.dumps({'name':'list_artifacts', 'arguments_json':'{}'}),
                'Thought: Ready.\nFinal Answer: ' + json.dumps(result),
            ]
            responses = iter(replies)

            def reply(*args, **kwargs):
                self.assertIsNotNone(get_execution_uuid())
                self.assertIsNone(get_trace_session())
                return next(responses), [], {}, {}

            with patch.object(Provider, 'send', side_effect=reply):
                job = run_next(store, pid)
            self.assertEqual(job['completion'], result)
            events = store.get(pid)['events']
            self.assertTrue(any(e['type']=='tool_result' and e.get('tool')=='list_artifacts' for e in events))
            self.assertTrue(any(e['type']=='model_response' and e['runner']=='crewai' for e in events))
