# What happens when an orders batch runs twice?

Order 1010 is worth $80. The next batch adds order 1042 for $40. Revenue should stay at $120 when that second batch runs again.

## How the pipeline works

dbt loads the two orders from [seeds/orders.csv](seeds/orders.csv) into DuckDB. Each run of [fct_orders.sql](models/fct_orders.sql) selects one batch. The output contract is one row per `order_id`, with its `amount`. Revenue is the sum of those amounts.

[replay.py](replay.py) loads batch 1, loads batch 2, records the rows, then repeats batch 2 and records them again. On a retry, append adds another copy of order 1042. The keyed delete+insert strategy replaces the existing order. The check compares both rows and total revenue so a matching total alone cannot hide a wrong result.

The demo runs on demand and uses a fresh temporary database for each strategy. For a failed run, see the [on-call runbook](RUNBOOK.md).

## Run the demo

From the ADE repository root, run

```bash
cd demos/orders-replay
docker compose up --build --exit-code-from replay
```

The demo runs the same dbt model with two incremental strategies in separate temporary DuckDB databases. Read the final JSON to compare the rows before and after the retry. With append, order 1042 appears twice and revenue reaches $160. With delete+insert keyed by order_id, the retry replaces the previous row. The demo succeeds only if it reproduces the exact duplicate and the fix preserves both expected rows.

## Run one strategy as a CI check

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python replay.py --check append
python replay.py --check 'delete+insert' --report report.json
```

Each command exits with status 1 if either snapshot differs from the expected rows or total. The append check should fail. Model execution errors also fail the run.

## Try it with ADE

[Follow the step-by-step project tutorial](tutorial/index.html) to create a project, run the workers, inspect the failed SQL, approve the fix and export the pipeline.

From the repository root on macOS, open the chapters in your browser with `open demos/orders-replay/tutorial/index.html`. On Linux, use `xdg-open demos/orders-replay/tutorial/index.html`.


This fixture checks a repeated batch with one row per order. It does not cover out-of-order updates, deletions or two writers updating the same order.
