"""Expose only deliveries received so far and record the output of each dbt run."""
import csv
import os
from pathlib import Path

from replay import dbt, snapshot


def run():
    root = Path.cwd()
    database = root / "check.duckdb"
    env = dict(os.environ, REPLAY_DB=str(database), REPLAY_TARGET=str(root / "target"),
               DBT_SEND_ANONYMOUS_USAGE_STATS="false")
    with (root / "deliveries.csv").open() as source:
        reader = csv.DictReader(source)
        columns = reader.fieldnames
        deliveries = list(reader)
    report = {}
    for name, batch in [("first_delivery", 1), ("baseline", 2), ("correction", 3),
                        ("repeat_correction", 3), ("stale_delivery", 4)]:
        if name != "repeat_correction":
            with (root / "seeds/orders.csv").open("w", newline="") as seed:
                writer = csv.DictWriter(seed, fieldnames=columns)
                writer.writeheader()
                writer.writerows(row for row in deliveries if int(row["batch"]) <= batch)
            dbt("seed", env, batch=batch)
        dbt("run", env, batch=batch)
        report[name] = snapshot(database)
    return report
