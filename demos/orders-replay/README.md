# What happens when an orders batch runs twice?

Order 1010 is worth $80. The next batch adds order 1042 for $40. Revenue should stay at $120 when that second batch runs again.

## How the pipeline works

dbt loads the two orders from [seeds/orders.csv](seeds/orders.csv) into DuckDB. Each run of [fct_orders.sql](models/fct_orders.sql) selects one batch. The output contract is one row per `order_id`, with its `amount`. Revenue is the sum of those amounts.

[replay.py](replay.py) loads batch 1, loads batch 2, records the rows, then repeats batch 2 and records them again. On a retry, append adds another copy of order 1042. The keyed delete+insert strategy replaces the existing order. The check compares both rows and total revenue so a matching total alone cannot hide a wrong result.

The demo runs on demand and uses a fresh temporary database for each strategy. For a failed run, see the [on-call runbook](RUNBOOK.md).

## Run the demo

For the ADE agent workflow, start with the [HTML workshop](TUTORIAL.md). For the standalone dbt experiment, start in the repository root. The following commands enter the example directory, build its container, and run both replay checks.

```bash
cd demos/orders-replay
docker compose up --build --exit-code-from replay
```

The demo runs the same dbt model with two incremental strategies in separate temporary DuckDB databases. Read the final JSON to compare the rows before and after the retry. With append, order 1042 appears twice and revenue reaches $160. With delete+insert keyed by order_id, the retry replaces the previous row. The demo succeeds only if it reproduces the exact duplicate and the fix preserves both expected rows.

## Run one strategy as a CI check

Start in the demo directory containing `replay.py`. This block prepares a Python environment and installs the demo dependencies.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

Reproduce the bug. Expect exit code 1 and a second copy of order 1042 in `after_retry`.

```bash
python replay.py --check append
```

Test the fix and save the before-and-after rows for review. Expect exit code 0, two orders and $120 in both snapshots.

```bash
python replay.py --check 'delete+insert' --report report.json
```

Each command exits with status 1 if either snapshot differs from the expected rows or total. The append check should fail. Model execution errors also fail the run.

## Try it with ADE

[Follow the step-by-step project tutorial](TUTORIAL.md) to have ADE build the first model from scratch. Then give the released pipeline a new requirement: a batch might arrive twice. ADE tests the inherited SQL, finds the duplicate, revises the model and reruns validation before asking you to approve the evidence.

In the dashboard, open **Evaluations** to compare the failed and passing reports. **Workflow** links to the exact versions you need to inspect before approving validation. The workshop index includes a captioned video of all four chapters.

In [Keep corrected amounts when old data arrives](TUTORIAL.md), order 1042 changes from $40 to $45. Inspect the failing and passing reports to see how ADE keeps a stale delivery from undoing the correction.

From the repository root on macOS, open the chapters in your browser with `open demos/orders-replay/tutorial/index.html`. On Linux, use `xdg-open demos/orders-replay/tutorial/index.html`.


This fixture checks a repeated batch with one row per order. It does not cover out-of-order updates, deletions or two writers updating the same order.
