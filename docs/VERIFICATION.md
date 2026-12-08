# Verification report

## Verification record

The checks below ran against ADE 0.1.0 on macOS with Python 3.13.

<details>
<summary>Reproduction details</summary>
<p>December 5, 2026. Python 3.13.7 on macOS 27.0.1 (arm64). Baseline commit <code>6cafabeba3390fb27a3941db1a00681d17aaed2e</code> with the repository-experience changes applied locally.</p>
</details>

| Capability | Evidence | Scope |
|---|---|---|
| Project stages, approvals, tool permissions, review and persistence | 87 automated tests passed with optional dependencies installed | Local test suite |
| Provider requests and external worker bridge | Mock provider endpoints and subprocess tests | Protocol and scoped tools |
| CrewAI adapter and MCP | Automated adapter and session tests | Local tests with mocked model responses |
| Orders workshop | All four chapters executed in a fresh Bash lab with separate ADE and dbt environments | Scripted work with real dbt and DuckDB queries |
| Clean wheel installation | Built and installed into a fresh environment outside the checkout. Loaded the catalog and served the installed dashboard assets | Python 3.13.7 on macOS |
| Documentation | Strict site build, local link and asset checks, rendered workshop HTML included | Local build |
| Catalog and evaluation cases | 56 agents, 57 skills, 21 tools, 29 requirements and 9 evaluation cases validated | Catalog and case structure |

The orders workshop produced two orders and $120, reproduced an append-only retry at $160, and returned to $120 after the fix. Metadata discovery identified the seed parent and an independent query found two distinct order IDs. A late correction changed the expected total to $125. The passing stale-delivery report preserved that total.

Live hosted inference, evaluator quality, private warehouse connections, multi-user security, and production throughput are outside this verification. GitHub Pages deployment has not been verified. Historical mock workflow and SQLite fixture checks remain documented in the tests.

## Deliberate implementation limits

- Single trusted human; whole-project JSON documents stored transactionally in SQLite.
- Initial routing uses rules. Role selection can be adjusted through proposed specialists. Custom profiles are maintained in configuration. Profile changes and derived projects use the CLI.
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
```

Failures return nonzero exits. The live evaluation runner also exits nonzero when expected verdicts do not match.

## Orders workshop onboarding review

A walkthrough started from the repository README and used a fresh project directory. The revised HTML command blocks were run in order in Zsh. The UI review included opening the metadata evidence map and the correction test report from the workflow. These are observations from a simulated first-use review.

| Where a reader could get stuck | Change made | Check |
| --- | --- | --- |
| The README starts a general dashboard, while the workshop launches its own. | Add a first-time entry point and explain the terminal, guide and dashboard before setup. | Start with the HTML guide alone. |
| Chapter 1 expected a retry heading and printed a port before startup was confirmed. | Use the actual build request as the checkpoint and read the bound address from the server’s startup log. | The four project links share the running lab’s address and have different project IDs. |
| Several identical “Continue” headings obscured what was about to run. | Name the design, planning, validation, handover and retrospective steps. | The initial load finishes with two orders and $120. |
| Multiple testing artifacts have the same title. | Follow the validation job in Workflow → Build by attempt and artifact version. | The retry test moves from $160 to $120. The stale correction test moves from $120 to $125. |
| The analysis approval required escaped JSON. The discovery project still displayed “active” after the last step. | Add a plain approval command and identify “Discovery complete” and the dataset evidence map as the stopping point. | The map names seed.orders_replay.orders as the parent of fct_orders. |
| The final exercise uses “version” for incoming data and for generated SQL. | Identify each version by its field and the question it answers. | The passing stale-delivery report references SQL version 2 and preserves order 1042 at $45. |
