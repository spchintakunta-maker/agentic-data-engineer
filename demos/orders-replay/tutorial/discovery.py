"""Record a read-only metadata investigation using the tutorial inventory."""
import argparse
import json
from pathlib import Path

from ade.service import Service
from ade.store import Store

GOAL = "Trace the orders reporting table to its source using the dbt inventory."


def run(service, action, project_id):
    if action == "start":
        project = service.call({"action": "create", "goal": GOAL, "profile": "analysis"})
        project_id = project["id"]
    elif service.store.get(project_id)["goal"] != GOAL:
        raise ValueError("Select the analysis project created by this exercise.")

    def call(action, **fields):
        return service.call(dict(action=action, project_id=project_id, **fields))

    if action == "inspect" and call("get")["stage"] == "requirements":
        call("advance")
    while call("get")["runnable_jobs"]:
        job = call("handoff")
        auth = {"job_id": job["job_id"], "lease": job["lease"]}
        result = dict(status="complete", questions=[], feedback_responses=[], evidence=[])
        if job["agent"] in ("coordinator-agent", "discovery-lead-agent"):
            if job["agent"] == "coordinator-agent":
                agent, task = "discovery-lead-agent", "Trace the orders model using the approved inventory."
            else:
                agent, task = "metadata-discovery-agent", "Read the metadata export and report the upstream asset."
            result["assignments"] = [dict(key="trace", stage="discover", agent=agent,
                                          task=task, acceptance="Identify the model and its declared parent.")]
            body = task
        elif job["agent"] == "metadata-discovery-agent":
            assets = call("tool", **auth, name="read_metadata", arguments={})
            body = json.dumps(assets, indent=2)
            result["evidence"] = [{"tool": "read_metadata", "assets": assets}]
        else:
            raise ValueError("Unexpected job in tutorial analysis project.")
        call("complete", **auth, result=dict(result, summary=job["context"]["task"], artifact=body))
    print(project_id)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("start")
    commands.add_parser("inspect").add_argument("project")
    args = parser.parse_args()
    run(Service(Store(), metadata=args.inventory), args.action, getattr(args, "project", None))
