# Managed tools and extension points

`config/tools.json` is the machine-readable schema registry. `ade/tools.py` implements the broker. Tool names in Markdown alone do not create capabilities.

| Tool | Implemented behavior | Important boundary |
|---|---|---|
| `request_handoff` | Queue evaluated, versioned technical collaboration and return jobs | Role routes, bounded depth, design changes reopen approval; no human approval capability |
| `list_agents` | Concise hierarchy and role descriptions | No bulk loading of skill bodies |
| `list_artifacts`, `read_artifact` | Project-scoped inventory and immutable version reads | No arbitrary project selection by the worker |
| `ask_question` | Persist a question, choices and recommendation | Cannot answer for the human |
| `read_memory` | Project decisions and role-scoped approved lessons | Proposed lessons excluded |
| `propose_agents` | Record suggested specialists | Acceptance is a human action |
| `list_source`, `read_source` | Bounded read-only repository discovery | Root containment, secret-name/hidden-path exclusions, 128 KB files, 500-file list |
| `read_metadata` | Inspect an explicitly supplied metadata-only export | No data-row reads or SQL tools for metadata discovery |
| `list_workspace`, `read_workspace` | Inspect generated files and their canonical versions | Detect external modifications |
| `write_workspace` | Generate bounded files with owner and immutable history | Writes only inside project workspace, never source repository |
| `check_workspace` | Parse Python syntax and JSON-compatible config | Does not execute generated Python or validate business semantics |
| `profile_fixture` | Null counts and cardinality over supplied synthetic rows | At most 10,000 rows and 2 MB |
| `validate_fixture` | Composite uniqueness, required fields and reference membership | Results apply only to supplied fixture |
| `run_sql_fixture` | Read-only SQLite query over table `fixture` | No attachment or writes; 1,000-row output cap and query time budget |
| `run_incremental_suite` | Execute a candidate SQL merge against a multi-run CDC contract | Fresh in-memory SQLite only; default candidate is bundled reference SQL |
| `run_publication_suite` | Replay a gated run, check consumer visibility during rebuild, and reconcile output with recorded state after failure and recovery | Bundled synthetic SQLite example. It does not execute project code. |
| `propose_lesson` | Store lesson, scope, provenance and counterexample | No automatic promotion |

## Incremental fixture contract

Tables `incoming` and `target` contain `id`, `day`, `amount`, `version`, `deleted`. A greater version replaces the target row. Equal or lower versions do not modify it. Deletes remain tombstones. Expected snapshots are independent of candidate SQL and preserved immutably.

The suite tests initial load, identical replay, inserts in a new day, late arrival and historical updates, changed equal-version replay, stale replay, tombstones, stale resurrection attempts, rollback on an injected pre-commit failure, recovery, and historical backfill. Incoming IDs are unique per batch. Multi-event deduplication within a batch and physical warehouse partitions need additional fixtures/integration tests.

## Adding an external connector

1. Define the exact input/output schema and trust boundary.
2. Implement a connector-specific adapter with read/write separation, explicit credentials, timeout, output cap and redaction rules.
3. Register it in the broker; allow it only for relevant roles.
4. Add positive and negative tests, including denial through alternative routes.
5. Document the execution environment and cost boundaries.
6. Keep production mutation disabled unless the project's policy is explicitly extended.

Not bundled: Snowflake/BigQuery/S3/Glue/live lineage connectors, Jira/Confluence writes, dbt or Airflow deployment, arbitrary shell execution, or a general Python-code sandbox. The metadata-export interface is the initial portable integration seam. Missing capabilities return blocked; they are not fake successful adapters.

The source root should contain only relevant, appropriate code and documentation. Filename filtering cannot guarantee that every file is free of sensitive information.
