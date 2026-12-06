# Architecture and tech stack

[Documentation index](README.md) · [How agents hand off work](ORCHESTRATION.md) · [Runner setup](HARNESSES.md)

## System overview

The dashboard and CLI operate on the same local workspace. When a project is ready to run, ADE gives one worker a job, a lease that expires on completion or recovery, and the tools allowed for its role. The worker submits a result through ADE so the next reviewer can inspect the artifact and its evidence.

```mermaid
flowchart TD
    UI["Browser dashboard"] --> API["Local HTTP server"]
    API --> Service["ADE service"]
    CLI["ADE CLI"] --> Service
    Service --> Runtime["Job runtime"]
    Runtime -->|Issue eligible job| Worker["CrewAI, direct runner, or external harness"]
    Worker -->|Tool request| Broker["Scoped tool broker"]
    Worker -->|Submit result and assignments| Runtime
    Runtime --> State["SQLite project records"]
    Broker --> Files["Source reads and workspace files"]
```

## Technology stack

| Component | Implementation | Why it is here |
|---|---|---|
| Dashboard | HTML, CSS and JavaScript served by Python over loopback | Open it in a browser to answer questions, comment on a specific artifact version, and approve stages. |
| CLI and service | Python 3.11+, JSON commands | The browser and terminal act on the same projects. Installed clients can use `ade worker` from another checkout. |
| Agent execution | CrewAI by default for managed jobs, optional direct Python runner, external CLI bridge | Choose the model in ADE for managed jobs or in the external harness for a delegated job. |
| Durable records | SQLite under `ADE_PROJECTS_ROOT` | Keep project history, approvals, user preferences, and scoped lessons across restarts. |
| Source and generated files | Project Git worktree, or a read-only source folder and separate outputs | Inspect source and export changes for review. |
| Roles, skills and tools | Markdown role and skill definitions, generated JSON catalogs, Python tool functions | Each job receives the instructions and permissions for its assigned role. |
| Verification | Python unittest and catalog validation | Exercise runtime behavior with fixtures and check that roles, skills, and tools agree. The optional demo uses dbt and DuckDB. |


## 1. Product goal and scope

Reduce the human effort required to deliver accepted data-engineering work. Track accepted outcomes, revision cycles, human interventions, tool evidence and model usage. Do not equate agent count, tokens, commits or generated lines with productivity.

The user talks to one coordinator. The UI is a project control center: projects, current stage, agent activity, artifacts, questions, review batches, decisions and memory. Specialists supply work; the coordinator explains and routes it. Runtime state remains authoritative when an agent's narrative disagrees with actual execution.

## 2. Components

`Store` provides transactional SQLite persistence. `Service` is the shared human command boundary. `runtime` claims one job, constructs scoped context, brokers tool calls and persists completions. `Broker` derives permissions from the job's agent. `Provider` translates model protocols. `LocalServer` serves the static UI and invokes the same service methods used by the CLI.

SQLite stores project documents and approved lessons. This deliberately simple implementation writes a project JSON document transactionally; it is suitable for a personal workbench, not high-volume multi-user orchestration. Normalize events and artifacts into separate tables before scaling to very large histories.

## 3. Agent topology and task selection

The coordinator owns intake. Requirements and workflow planning establish scope; code, metadata, business and environment discovery supply evidence. The architect coordinates section authors. Builders implement accepted tasks. The testing lead coordinates independent verification. Reviewers assess technical quality. Artifact and documentation writers organize evidence and present concise review packets. Evaluation and retrospective cover both the deliverable and the process.

The initial profile router uses simple keywords and defaults to pipeline. It is not an intelligent classifier. A coordinator job runs first, can ask dynamic questions, and can propose additional specialists. Proposals need human acceptance in this version. Profiles can be selected explicitly at project creation; custom profiles are added to version-controlled configuration. The CLI can change a profile with an explicit reason, archiving old jobs and invalidating approvals. It can derive a linked project by reference or copy; approvals never carry over. These controls are CLI-only in v0.1.

New projects start with the coordinator. Leads and planners publish assignments directly or include them in their completion. Profiles suggest roles. The job runner claims eligible assignments in the current stage, tracks attempts, and checks human gates. A worker can request an evaluator when it submits a result. Existing projects retain their evaluation policy. A revise verdict requeues the same owner; a pass completes it. Three attempts end in a blocked state. Evaluation is not recursively evaluated; separate benchmark cases assess the evaluator.

## 4. Agent and skill contracts

Agents own responsibility, permissions and outputs. Skills contain reusable procedures. Each invocation loads one role file, its two declared skills, task context, project decisions, relevant approved lessons, prior evaluations and assigned feedback. Other artifacts are listed by ID and retrieved on demand. The full skill catalog is not loaded into every model request.

Agent Markdown is human-readable; the generated registry is executable configuration. `scripts/build_catalog.py` is the source for both. CI checks catalog consistency. Editing a generated file without updating the generator is discouraged because regeneration would overwrite it.

## 5. Durable execution

A transaction claims one queued job per project and issues a random capability lease. The packet includes that lease; worker calls must identify the same project, job and lease. Pause blocks further accepted calls. Recover is an explicit human action on a paused project; it invalidates leases and returns abandoned running jobs to the queue. Old workers cannot commit a completion after recovery.

Stages advance only after jobs finish. Mandatory gates additionally require a human decision matching the current evidence fingerprint. `drive` runs until a gate, question, blocked job, proposal, pause or its job budget. Jobs and questions survive process restarts. Network requests are bounded by a 60-second timeout and eight model/tool rounds per invocation. A project has one active job, but separate projects can run independently.

Pause is cooperative: an in-flight API request may finish and incur provider cost. Its result cannot commit while the project is paused. A managed tool already executing may finish; this is not process preemption or an OS sandbox.

## 6. Artifact and generated-file model

Each artifact has an ID, owner, stage, title and immutable numbered versions. Each version contains text, hash and timestamp. File-producing tools additionally associate a safe relative path. Git-backed projects read and write inside their own branch under `worktrees/PROJECT_ID/`. Projects using a plain source folder write under `workspaces/PROJECT_ID/`. Writes are bounded, atomic file replacements, ownership checked and versioned in project state. Reads verify the file against its recorded artifact.

Filesystem writes and SQLite commits are not a single distributed transaction. A crash between them can leave a mismatch; the read tool detects and blocks inconsistent files instead of trusting them. The versioned artifact is the recovery authority. Export reconstructs generated files from canonical artifact versions.

Editing an earlier artifact invalidates that stage's and later approvals, advances the context epoch, rewinds the current stage if needed, and requeues completed downstream work. This is intentionally conservative. Fine-grained dependency invalidation is future work.

## 7. Questions and conversations

Human messages queue coordinator jobs. Agent questions carry the asking role, options, recommendation and original text. Answers are immutable; corrections should be new clarifications. The same question is resolved once, regardless of interface. A second answer is rejected. Dynamic question generation requires a live model or external harness; deterministic routing alone does not synthesize a conversation.

Explicit rationale, answers and tool results are captured; private model chain-of-thought is neither requested nor required.

## 8. Review lifecycle

A review is anchored to an artifact ID and exact version. Each comment records Unicode code-point offsets, the selected quotation and feedback. Draft comments do not trigger work. Submission freezes the batch and routes all comments to the owning agent. Cross-section design feedback also schedules architect reconciliation.

The agent must respond to every assigned comment with evidence before completing. Responses mark comments addressed; only the human resolves them. A review on an older version cannot be approved even when its content later returns to the same text. Original anchors remain readable after deletion or rewriting.

Artifact approval is distinct from a stage gate. Stage approval checks incomplete jobs, questions and unresolved feedback. A gate records the human's exact words and an evidence fingerprint. Browser and CLI use the same service, but unrestricted external harnesses must not be granted the human approval channel.

## 9. Memory and learning

Project memory is the project's factual history: answers, decisions, versions, feedback and tool evidence. An agent's current invocation is temporary context, not an independent authoritative memory store. Artifact writer organizes provenance; runtime preserves original records.

Retro proposes reusable lessons with text, role scope, source evidence and counterexamples. The human approves, rejects or defers each proposal. Approval stores a reusable lesson; retrieval filters by role or `all`. A new lesson is a new versioned proposal, not a silent overwrite. The current implementation uses exact role scope, not semantic search or framework-tag filtering. Those are extension points.

Proposed prompt/skill edits remain recommendations. Runtime never rewrites its own policy automatically. Regression evaluation should precede promotion; v0.1 records the human decision but does not automatically enforce a completed live-model benchmark for each lesson.

## 10. Tools and execution boundaries

The broker exposes explicit schemas and checks role allowlists. Source reads exclude hidden/protected paths, credential-like filenames, symlink escapes and files larger than 128 KB. Discovery traversal is capped. These checks reduce accidental exposure; they cannot identify every sensitive value in arbitrary source text. Users must choose an appropriate source root.

Metadata reads require a schema-only export with allowed fields. Fixture tools operate on explicitly supplied synthetic data in memory. Read-only SQL uses SQLite authorization and a time budget. Incremental tests allow writes only to a fresh in-memory database; no warehouse connection exists.

Python syntax checking parses ASTs and does not execute code. Arbitrary Python tests, Airflow execution, dbt warehouse runs, and vendor SQL compatibility require an explicit external test environment. Generated tests are not evidence of test execution.

## 11. Models and harnesses

A model is a protocol endpoint; a harness is a client that manages an agent session and tools. Neither owns workflow state. The completion and tool contracts are the stable integration seam.

Direct adapters support Anthropic Messages and OpenAI-compatible Chat Completions. LiteLLM or an equivalent gateway can route supported proprietary or open-weight models. The runner does not assume a particular vendor model name. OpenAI Responses-only endpoints require another adapter or gateway. Different providers can differ in schemas and tool-calling behavior; protocol tests do not establish model quality.

External harnesses consume a JSON packet and use `ade worker` for scoped tools and completion. MCP clients can use the optional stdio adapter, `ade mcp PACKET`, for the same assignment. No undocumented harness CLI flags are assumed.

## 12. Local UI security

Server binds only `127.0.0.1`. The dashboard opens directly. API requests require the exact local Host and Origin and a JSON content type. Local processes can call the API. UI renders untrusted content with `textContent`; it does not execute artifact HTML. Content Security Policy disallows external assets and framing. The server serves a fixed asset map rather than arbitrary filesystem paths.

The human CLI is trusted local access. Authentication protects browser requests, not an attacker running as the same OS user. Do not expose the server through a tunnel as a multi-user service.

## 13. Observability, reliability and cost

Events capture job attempts, model usage when provided, tool arguments/results, artifact versions, reviews, approvals and failures. API keys are never persisted. Tool outputs and source excerpts can still be sensitive and must stay private. There is no dollar-cost estimate without configured provider prices. Revision, tool-round, fixture-size and execution budgets bound work; hard token-cost budgets and telemetry exports are future extensions.

A SQLite backup must include a consistent database snapshot; copying only the main DB while WAL writes are active is unsafe. Stop the server/runner before a simple directory backup, or use SQLite's backup API.

## 14. Verification and release

Automated tests cover state transitions, stale decisions, review routing, scoped tools, path escapes, provider wire formats, live HTTP server behavior, bounded evaluations and real repeated-load checks. A scripted provider exercises every stage of a project while keeping approvals explicit. Mutation tests prove selected checks detect broken behavior. Browser testing verifies text selection, draft persistence, submission and answers.

Live hosted-model quality, real warehouse behavior, native harness execution and production scale are explicitly unverified in this release. See VERIFICATION.md. Release review produces an export; it never deploys or pushes git.

## Isolation and persistence tradeoffs

Separate Git worktrees let two ADE projects start from the same repository while keeping changes on different branches. The managed broker checks the worktree before reading or writing project files. A plain output directory is simpler for projects without a repository. An OS sandbox or container would be necessary for stronger isolation from external clients that can run arbitrary commands.

SQLite provides durable local state without a separate database service. It also keeps related changes, such as a review and its affected tasks, in one transaction. The current whole-project records and sequential execution suit a local workbench. A shared multi-user service would require a different trust and concurrency model.
