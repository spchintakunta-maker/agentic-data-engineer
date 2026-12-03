# Orders replay on-call runbook

Use this when the orders replay check fails or when reviewing a change to the incremental model. The demo uses synthetic orders in local DuckDB. No warehouse rollback or backfill is needed.

## Check the result

Run from the demo directory in the Python environment with dbt and DuckDB installed. The saved integration run used dbt Core 1.9.11 and dbt-duckdb 1.9.6.

```bash
python replay.py --check 'delete+insert' --report replay-result.json
```

Open the report and compare `before_retry` with `after_retry`. Both should contain exactly `[[1010, 80], [1042, 40]]` and revenue of `120`. Exit code 0 means both snapshots matched.

| Symptom | What to check |
|---|---|
| Revenue starts at 120 and rises to 160 | Look for a second row for order 1042. This is the expected failure for the append control. If it happens in the candidate model, inspect the configured strategy and the key used to replace the row. |
| The first snapshot is already wrong | Check the seed file and the model’s batch filter. Verify that batches 1 and 2 each selected the intended order before investigating retry behavior. |
| dbt exits before a new report is written | Read the first dbt error in the terminal output. Check the installed adapter, profile, and model compilation. A report left over from an earlier run cannot establish what happened in this run. |

## Verify a fix and hand it off

Rerun the same check against the revised model. Each invocation builds a fresh database and replays the batch inside it. Keep the failing and passing reports under separate names. Record the SQL version, strategy, affected order, and both revenue totals so the next engineer can reproduce the result.

In the saved ADE demo, open **Agents → sql-builder-agent → Artifacts → models/fct_orders.sql** for the SQL versions. Open **Agents → sql-review-agent → Artifacts → SQL findings** for the matching before-and-after rows. Version 1 reproduced the duplicate. Version 2 passed the replay check.

This check covers a retry with unchanged input. Late updates, source deletes, and concurrent writers need separate cases before extending the claim to those scenarios.
