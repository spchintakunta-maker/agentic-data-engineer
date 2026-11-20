# Agentic Data Engineer

**One coordinator. Specialized agents. Reviewable evidence. Your decisions.**

A local workbench for directing a team of data-engineering agents through discovery, design, implementation, validation, review, and retrospective. Use the browser to follow projects and comment on passages. Use any terminal-capable harness to execute scoped jobs, or connect a compatible model API directly.

**Status: runnable v0.1 reference implementation.** The workflow, local UI, review lifecycle, memory, tool boundaries, and synthetic data checks are implemented. Production warehouse connectors, arbitrary-code sandboxes, and production deployment are not included. The “100× engineer” goal is an ambition; this project makes no measured productivity claim.

## Start in two commands

Python 3.11 or newer. No third-party Python packages, Node build, API key, or model download is needed for the example. Run from this source checkout:

```bash
python3 -m ade demo
python3 -m ade serve
```

Open **http://127.0.0.1:8765** and paste the session token printed by the server. The demo executes a real SQLite incremental validation suite and creates a project with its contract, evidence, and a sample question. It does **not** simulate completed agent work.

```bash
python3 -m unittest discover -s tests -v
```

See [the walkthrough](docs/WALKTHROUGH.md) for a first review and [model/harness integration](docs/HARNESSES.md) for live work.

## What is included

- **54 role-specific agent contracts** with descriptions, ownership, scoped tools and skills, input/output contracts, escalation rules, and evaluation criteria.
- **55 repository-owned skills**, loaded only for the active role. These are not automatically installed into your personal harness configuration.
- **Five workflow profiles:** pipeline, configuration change, analysis, prototype, and bug fix. The initial router is heuristic; the coordinator can propose additional specialists.
- **One durable state store** shared by JSON CLI and local browser UI.
- **Versioned artifacts and generated files**, with author ownership, history, diffs, and source provenance.
- **Inline review:** select a passage, save draft comments, then submit the complete review once. Comments route to their owner; design changes also queue architect coordination.
- **Human gates:** requirements, design, task plan, validation/dev-run review, and release review. Changing earlier artifacts invalidates downstream approvals.
- **Evaluation loops:** each normal agent output is assessed by a separate evaluator; revisions stop after three attempts. Evaluator quality is assessed with separate benchmark cases, not infinite self-evaluation.
- **Project memory and approved reusable lessons**, retaining scope, source evidence, applicability limits, and the human decision.
- **Harness-neutral job packets and a restricted worker bridge**. Direct adapters support Anthropic Messages and OpenAI-compatible Chat Completions endpoints, including compatible LiteLLM/local-model servers.
- **Real local tools:** bounded source discovery, metadata export inspection, generated-file writes and syntax checks, fixture profiling, uniqueness/reference checks, read-only SQL, and repeated incremental-load scenarios.

## Workflow

```mermaid
flowchart TD
    Human["You: CLI or local UI"] --> Coordinator["Coordinator"]
    Coordinator --> Runtime["Durable workflow and tool broker"]
    Runtime --> Architect["Architect and section authors"]
    Runtime --> Builders["Builders and reviewers"]
    Runtime --> Testing["Testing lead and specialists"]
    Architect --> Evaluation["Role evaluation"]
    Builders --> Evaluation
    Testing --> Evaluation
    Evaluation --> Review["Artifacts, evidence and human review"]
    Review --> Runtime
    Review --> Retro["Retro and proposed lessons"]
```

The architect owns the integrated technical design: data model, per-task SQL/Python, DAG, integrations, governance/PII, costs, operations, dependencies, and validation. The testing lead coordinates schema, profiling, data quality, cross-table checks, reconciliation, incremental behavior, recovery, end-to-end, performance, and privacy validation.

The hierarchy establishes accountability. Narrow tasks can use a specialist directly without bypassing workflow gates.

## Ways to use it

| Mode | Model credentials | What executes |
|---|---|---|
| Local demo | None | Real synthetic SQLite checks and local review UI |
| External harness | Managed by your harness | Codex, Claude Code, or another client executes a scoped packet and returns a completion |
| OpenAI-compatible API | Endpoint-dependent | Tool loop against your explicitly configured endpoint/model |
| Anthropic API | API key | Tool loop using the Messages protocol |

A protocol-compatible endpoint is required; this does not promise that every model supports tool calling or follows the completion contract reliably. Models without tool support can still draft a completion through an external harness that manages tools.

## Repository map

| Path | Purpose |
|---|---|
| `agents/` | Individual role contracts |
| `skills/` | Scoped procedural knowledge |
| `config/agents.json` | Machine-readable role/permission registry |
| `config/workflow.json` | Stage definitions, profiles, gates and retry limits |
| `config/tools.json` | Tool descriptions and input schemas |
| `ade/` | State service, runtime, tool broker, adapters, CLI and server |
| `web/` | Local UI; no frontend build required |
| `tests/` | Deterministic integration, security-boundary and data tests |
| `evals/` | Versioned regression and holdout evaluator cases |
| `examples/` | Synthetic metadata, rows and configuration |
| `scripts/` | Catalog generation, harness bridge, evaluation and packaging |
| `docs/` | Design, walkthrough, traceability, contracts and publication guide |

## Documentation

- [Full technical design](docs/DESIGN.md)
- [Agent catalog](docs/AGENT_CATALOG.md)
- [Agent template and ownership](docs/AGENT_TEMPLATE.md)
- [CLI and completion contracts](docs/CONTRACTS.md)
- [Tools and extension points](docs/TOOLS.md)
- [Review, approvals and memory](docs/REVIEW_AND_MEMORY.md)
- [Evaluation methodology](docs/EVALUATION.md)
- [Requirement coverage](docs/REQUIREMENTS.md)
- [Verification report and limitations](docs/VERIFICATION.md)
- [GitHub publication](docs/PUBLISHING.md)

## Important boundaries

The managed runtime exposes no arbitrary shell, production warehouse writes, git operations, Jira/Confluence writes, or deployment tools. Source repositories are read-only; generated code goes to each project's workspace and explicit export. Metadata discovery cannot read source files or run data tools.

This is a **single-user local application**, not a hardened multi-tenant service. External harnesses with extra host tools are not contained by Markdown instructions or the worker bridge. Use the harness/OS sandbox for those capabilities. Project records can contain source excerpts; keep `.ade/` private and inspect exports before publishing.

No commits, pushes, or deployments occur automatically. MIT licensed; see [LICENSE](LICENSE).
