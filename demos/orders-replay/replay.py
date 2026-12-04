"""Replay one batch against both dbt models and compare the stored rows."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent


def dbt(command, environment, batch=1, strategy="append"):
    variables = json.dumps({"batch": batch, "strategy": strategy})
    subprocess.run(
        ["dbt", command, "--profiles-dir", str(ROOT), "--project-dir", str(ROOT),
         "--vars", variables, "--target-path", environment["REPLAY_TARGET"]],
        env=environment, check=True,
    )


def snapshot(database):
    import duckdb

    with duckdb.connect(str(database), read_only=True) as conn:
        rows = conn.execute("select order_id, amount from fct_orders order by 1, 2").fetchall()
    return {"rows": [list(row) for row in rows], "revenue": sum(row[1] for row in rows)}


def run(strategy, *, retry=True):
    with tempfile.TemporaryDirectory() as directory:
        database = Path(directory) / "orders.duckdb"
        env = dict(os.environ, REPLAY_DB=str(database), REPLAY_TARGET=directory + "/target",
                   DBT_LOG_PATH=directory + "/logs", DBT_SEND_ANONYMOUS_USAGE_STATS="false")
        dbt("seed", env, strategy=strategy)
        dbt("run", env, batch=1, strategy=strategy)
        dbt("run", env, batch=2, strategy=strategy)
        before = snapshot(database)
        if not retry:
            return {"first_load": before}
        dbt("run", env, batch=2, strategy=strategy)
        return {"before_retry": before, "after_retry": snapshot(database)}


def correct(snapshot_pair):
    expected = {"rows": [[1010, 80], [1042, 40]], "revenue": 120}
    return all(snapshot_pair[key] == expected for key in ("before_retry", "after_retry"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", choices=["append", "delete+insert"])
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    results = {s: run(s) for s in ([args.check] if args.check else ["append", "delete+insert"])}
    report = json.dumps(results, indent=2)
    print(report)
    if args.report:
        args.report.write_text(report + "\n")
    if args.check:
        return 0 if correct(results[args.check]) else 1
    broken = results["append"]
    expected_failure = {"rows": [[1010, 80], [1042, 40], [1042, 40]], "revenue": 160}
    return 0 if (broken["before_retry"] == results["delete+insert"]["before_retry"]
                 and broken["after_retry"] == expected_failure
                 and correct(results["delete+insert"])) else 1


if __name__ == "__main__":
    raise SystemExit(main())
