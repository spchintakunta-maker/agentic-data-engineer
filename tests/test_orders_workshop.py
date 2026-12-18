import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ade.runtime import drive
from ade.store import Store


WORKER_PATH = Path(__file__).resolve().parents[1] / "demos/orders-replay/orders_worker.py"
spec = importlib.util.spec_from_file_location("orders_workshop_worker", WORKER_PATH)
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)


class OrdersWorkshopIntakeTests(unittest.TestCase):
    def test_intake_stops_then_uses_answer_in_design(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(directory)
            project_id = store.create(worker.BUILD_GOAL)["id"]
            with patch("ade.runtime.managed_config", return_value=(None, worker.run_job)):
                def run():
                    return drive(store, project_id, source=WORKER_PATH.parent)

                self.assertEqual(run()["reason"], "questions")
                project = store.get(project_id)
                question, = project["questions"]
                self.assertIsNone(question["answer"])
                with self.assertRaises(ValueError):
                    store.approve(project_id, "requirements", "Approve without an answer")
                store.answer(project_id, question["id"], worker.WITH_BATCH)
                result = run()
                self.assertEqual((result["reason"], result["stage"]), ("human_approval", "requirements"))
                store.approve(project_id, "requirements", "Include source batch for tracing.")
                self.assertEqual(run()["stage"], "design")

            project = store.get(project_id)
            designs = [job for job in project["jobs"] if job["agent"] == "architect-agent"]
            self.assertIn("order_id, amount, and batch", designs[-1]["completion"]["artifact"])
            spec = next(artifact for artifact in project["artifacts"].values() if artifact.get("technical_spec"))
            self.assertIn("order_id, amount, and batch", spec["versions"][-1]["body"])
            self.assertIn("## Source artifacts", spec["versions"][-1]["body"])
            self.assertEqual(len(project["questions"]), 1)
