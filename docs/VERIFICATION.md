# Verification report

## Executed locally

- **53 automated tests** using Python 3.13.7 on macOS. Tests cover state persistence, mandatory gates, conservative approval invalidation, exact-version reviews, Unicode anchors, feedback routing and human resolution, question synchronization, role permissions, source path escapes, leases and recovery, bounded evaluation, scoped memory, project derivation/profile changes, standalone asks, generated files, exports, provider wire formats and the CLI/worker bridge.
- **Real SQLite incremental suite:** 11 sequential checks, including equal-version mutation attempts, stale tombstone replay, rollback, recovery and backfill. Logical day columns represent partitions; physical warehouse partition behavior is not asserted.
- **Mutation checks:** removing the version predicate or using insert-only logic fails meaningful assertions.
- **Complete scripted-model workflow:** advances through all stages, stopping at requirements, design, task plan, validation and release approvals. This validates orchestration, not model intelligence.
- **Mock HTTP protocol servers:** exercise both direct provider adapters without sending data to hosted models.
- **Browser interaction:** opened the local UI, selected a specific artifact passage, saved an anchored draft, submitted the review batch and answered a shared question. Replaced native prompts with application dialogs after identifying in-app browser incompatibility.
- **Independent skill exercise:** another agent executed the incremental validation skill against flawed SQL and identified real defects. Its findings improved the fixture and regression tests.
- **Catalog and schema checks:** role hierarchy, scoped skill references, tool registry, workflow profiles and requirement file links.
- **Packaging checks:** clean archive extraction, byte compilation and source test run; generated runtime assets are also included in the package build layout.

## Not executed or established

- No paid/hosted model inference or live evaluator benchmark. Nine benchmark cases and a runner are included; their existence is not a measured quality score.
- No live Codex/Claude Code session executed this project's worker protocol. The portable bridge itself is tested through a subprocess.
- No warehouse, cloud catalog, IAM, dbt, Airflow or production data access.
- No production throughput, physical partition behavior, multi-user security, long-running durability soak test or 100× productivity measurement.
- No GitHub repository creation, commit, push or deployment.
- CI is supplied but has not run on GitHub; local results do not claim a Linux/Python 3.11 CI pass.

## Deliberate implementation limits

- Single trusted human; whole-project JSON documents stored transactionally in SQLite.
- Initial routing is heuristic. Role selection can be adjusted through proposed specialists; custom profiles are maintained as configuration. Profile changes and derived projects are CLI-only.
- General YAML syntax is not parsed: JSON-compatible YAML is supported by the syntax checker. Other YAML needs an explicit validator integration.
- Generated Python is syntax checked, not executed by the managed runtime. Arbitrary-code execution needs a separately enforced sandbox.
- Polling updates job views; artifact pages preserve the current review and expose explicit refresh to avoid destroying selections/draft text.
- Typed but unsaved comment text is tab-local. Anchored draft comments are persisted after Save draft comment.
- Evaluation criteria exist for every role, but the catalog is not comprehensively benchmarked against real tasks yet.
- Lesson promotion requires a human decision, but automatic regression enforcement, expiration and revocation are future work.

## Reproduce

```bash
python3 -m unittest discover -s tests -v
python3 scripts/validate_catalog.py
python3 scripts/evaluate.py
python3 -m ade demo
```

Failures return nonzero exits. The live evaluation runner also exits nonzero when expected verdicts do not match.
