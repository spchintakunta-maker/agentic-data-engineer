# Agent orchestration

[Documentation index](README.md) · [System architecture](DESIGN.md) · [Agent catalog](AGENT_CATALOG.md)

## Current flow

### From your request to the release summary

Open the dashboard, choose **New project**, and enter the outcome you want. For example: “Build an incremental orders pipeline. Replaying yesterday’s batch must leave revenue unchanged.” Choose **Run until input needed** to start managed execution. You can also create the project through the CLI and have an external harness claim its first job. In both paths the coordinator receives your goal.

```mermaid
flowchart TD
    User["You submit the pipeline goal"] --> Intake["Coordinator clarifies success criteria"]
    Intake --> Scope["Workflow planner recommends specialists; you approve requirements"]
    Scope --> Discover["Discovery lead gathers source, schema and business evidence"]
    Discover --> Design["Architect assesses change impact and proposes the design"]
    Design --> Plan["You approve design; development lead and task planner assign work"]
    Plan --> Build["You approve the plan; SQL builder writes the model"]
    Build --> Review["SQL reviewer checks the version and replay logic"]
    Review -->|Fix requested| Build
    Review -->|Accepted| Test["Testing lead gathers validation results"]
    Test -->|Implementation defect| Repair["Development lead assigns a fix"]
    Repair --> Build
    Test -->|Contract must change| Design
    Test -->|Evidence ready| Summary["You approve validation; coordinator summarizes the release"]
    Summary --> Delivery["You review the code, checks and remaining gaps, then approve release"]
    Delivery --> Retro["Retro agent receives feedback and attempt records"]
    Retro --> Lesson["Retro agent records findings and proposes scoped lessons"]
    Lesson --> Decision["You approve, edit, reject or defer a lesson"]
    Decision -->|Approved| Future["Matching agents receive the lesson on future attempts"]
```

This is an example route. The coordinator and leads select the specialists. Agents take separate turns, with optional independent evaluation. The runner saves attempts, versions and approvals in SQLite. For the detailed build and evaluation turns, see the next diagram.

**What you receive.** The generated SQL is a versioned artifact with a corresponding file in the project workspace. The testing lead gathers evidence for the accepted version. At release, the documentation writer can prepare the review packet and the coordinator brings the results back to you. For the orders example the summary should identify the model version, the revenue before and after replay, which environment ran the check, and any outstanding warehouse test. You can inspect the artifacts, request changes, approve release, or export the project. Release approval records your decision; deployment is external. The final workflow stage is retro. See [how process feedback reaches future agents](REVIEW_AND_MEMORY.md#give-feedback-on-the-ade-process).

### Inside the build and review loop

```mermaid
sequenceDiagram
    participant P as Task planner
    participant A as ADE and SQLite
    participant B as SQL builder
    participant R as SQL reviewer
    P->>A: Submit build task and dependent review
    A->>B: Publish assignments and start eligible build
    B->>A: Submit SQL version 1
    A->>R: Start review of version 1
    R->>A: Request a fix for duplicate orders
    A->>B: Reopen same assignment for attempt 2
    B->>A: Submit corrected SQL version 2
```

The reviewer receives the revised builder output on its next turn. New projects request an evaluator by setting `request_evaluation: true` in a completion. Older projects retain their existing review policy. A project created with `evaluation_policy: "always"` uses an evaluator on every ordinary completion.

### Agent operations

Leads and the task planner can call `assign_work` to save assignments immediately in new projects. Stable plan keys make a retry safe. They can also submit a plan with their completion. A reviewer submits `request_changes` in its result. SQLite records the finding and reopens the builder and reviewer in the same transaction.

### Optional task templates

The [task catalog](../config/tasks.json) holds reusable instructions and expected outputs. A planner sees the titles for roles it can assign. It can choose one template per assignment or write a custom task. For example, after assigning a builder a job with the key `build_orders`, the planner can add this review to the same plan.

```json
{
  "key": "review_orders",
  "agent": "sql-review-agent",
  "stage": "build",
  "template_id": "review_sql_replay",
  "task": "Review the orders merge keyed by order_id.",
  "acceptance": "Replaying yesterday's batch leaves total revenue unchanged.",
  "depends_on": ["build_orders"]
}
```

The assignment supplies the project details and dependencies. ADE saves a copy of the selected template with the job. CrewAI and external workers receive that copy on each attempt, even if someone later edits the catalog. To add a template, give it a unique key, an existing agent, a title, instructions and an expected output in the catalog. Run `python3 scripts/validate_catalog.py` to check it.

## Who owns the work?

| Role | Responsibility |
|---|---|
| Coordinator | Tracks project status, delegates through leads, summarizes results, and brings decisions to the human. |
| Discovery lead | Coordinates business, code, metadata, and environment discovery. Code discovery finds implementation patterns. Metadata discovery inspects a schema export. The lead brings the findings together. |
| Architect | Owns the technical design. Before finalizing it, the architect uses change-impact analysis to identify affected assets, consumers, dependencies, and integration points. |
| Development lead | Reviews the workflow planner’s proposed stages and specialists. After design approval, the task planner breaks the work into tasks. The lead coordinates builders and reviewers and consults the architect on design questions. |
| Testing lead | Coordinates validation specialists, gathers evidence, and sends implementation defects to development. |

## What happens when validation fails?

Suppose an incremental orders load duplicates a row on retry. The route depends on whether the approved design already specifies the correct behavior.

```mermaid
flowchart TD
    Test["Testing lead records the failed check"] --> Dev["Development lead examines the evidence"]
    Dev -->|Implementation defect| Fix["Builder fixes and reviewer checks"]
    Fix --> Verify["Testing lead verifies the result"]
    Dev -->|Approved contract must change| Design["Architect revises the design"]
    Design --> Gate["Human reviews the new design"]
    Gate -->|Approved| Plan["Development replans downstream work"]
```

These arrows show responsibility for each decision. The runner starts one job at a time per project. A worker can request independent evaluation. The coordinator handles human decisions. The development lead and architect can exchange technical questions directly.

## Default execution

A new project starts with one coordinator assignment. The coordinator and leads choose work. The profile is a suggested list of specialists for each stage. The workflow planner recommends a route; the task planner can turn an approved design into builder and reviewer assignments. The runner checks permissions, persists the plan in SQLite, and issues one lease per project at a time.

A lead or task planner can include `assignments` in its structured completion. Each entry names an owner, stage, task, acceptance criterion, and optional prerequisites. The packet lists the targets available to that role. In this example the reviewer becomes eligible once the SQL builder finishes.

```json
{
  "assignments": [
    {"key":"load","agent":"sql-builder-agent","stage":"build","task":"Implement the approved replay key.","acceptance":"A repeated batch preserves revenue."},
    {"key":"review","agent":"sql-review-agent","stage":"build","task":"Review the replay logic.","acceptance":"Cite the retry result.","depends_on":["load"]}
  ]
}
```

Dependencies can reference earlier entries in the batch or existing job IDs. A lead can assign itself a consolidation task after its specialists. ADE publishes the assignments when the author’s completion is accepted. If an agent has already planned a later stage, those assignments run there. An empty stage returns to the coordinator for direction. Human gates remain in force. Design approval requires completed change-impact analysis followed by an architect's design.

### When a reviewer requests a fix

A matching builder/reviewer pair can use `request_changes` in the review completion. For example, the SQL reviewer supplies the SQL builder's prerequisite job ID, the artifact version it reviewed, and a concrete reason. When the review is accepted, the same builder assignment reopens and the reviewer waits for its revision. Each claim starts a separate attempt. A satisfied reviewer omits the request. Exhausting the attempt budget blocks work for human attention. Other specialists use lead handoffs for cross-team work.

## Direct handoffs

`request_handoff` records a request with target, kind, task and 1–20 existing artifact IDs. The runtime derives the sender from the leased job and pins evidence versions. Parent/child routes are allowed for the relevant leads. Peer routes explicitly allow development lead ↔ architect and development lead ↔ testing lead. Evaluator assignment is runtime-only.

Example from development lead:

```json
{"target":"architect-agent","kind":"consultation","task":"Does the approved join contract permit multiple settlements per payment?","artifact_ids":["actual-design-artifact-id"]}
```

Replace the example artifact ID with an ID returned by `list_artifacts`.

A tool call returns `pending_completion` on new projects. The requesting worker must finish its report with `status: complete` (meaning its current investigation is complete, not that the consultation is answered). After the report is accepted, ADE queues the target and schedules a return job for the sender. Evidence and dependency results are in the packet. Nested consultations finish before their outer return jobs. Rejected requests do not dispatch. Failed/blocked targets keep dependent work unfinished.

Requests are bounded to four per job attempt, depth four, and forty per project. Exhaustion requires human intervention rather than unbounded agent conversation. Technical handoffs are separate from human questions, which still go through the coordinator inbox.

## Architecture changes during development

Development lead can directly consult architect. If the approved design must change, development lead or architect requests `kind: design_change`, targeting architect. This must be the only handoff in that attempt.

When ADE accepts the report, it takes these steps.

1. Invalidates design and downstream approvals and returns to design.
2. Queues change-impact analysis, then architect revision, then independent architecture review.
3. Requires a new human design approval before task planning and rebuilding.
4. Archives superseded downstream evaluations and consultations, preserves their evidence, and requeues downstream work. Rebuilt work receives new attempt records.

The architect must explicitly identify which previous contracts the revised design supersedes. Consultation output alone cannot authorize changing an approved contract. The runtime enforces routing and gates, but classification of a semantic change still relies on agent reasoning and review.

This version pauses the downstream stage as a whole. Dependency-aware continuation of unaffected build tasks is not implemented. A routine validation defect can go testing lead → development lead → builder and reviewer → testing lead without a coordinator relay, provided the approved design remains valid. For a contract change found during validation, testing lead sends evidence to development lead, which can request an architect design change. Impact to scope or business requirements must escalate to the coordinator and human.

## Existing projects

New projects use agent assignments. Existing projects keep their saved profile queues; a human can use the existing `profile_change` action to replan with the same profile. That action archives jobs and restarts requirements approval; it does not silently preserve old approvals. Existing artifacts remain available as evidence.

## Verification

`tests/test_orchestration.py` exercises evaluated direct handoffs, immutable evidence, nested responses, rejection, route denials, depth limits and design-gate reopening. Deterministic tests do not establish hosted model behavior or production connector availability.

### Test a build before release approval

When a builder completes an accepted assignment that wrote a workspace file, ADE pins the file ID and version for testing. A planned Validation check that depends on the builder becomes eligible as soon as its prerequisites finish. If there is no linked check, ADE assigns the testing lead. During Build, ready validation work takes priority over ordinary queued build tasks. One worker runs at a time.

The worker reads the pinned versions and returns `validation_outcome` (`passed` or `needs_fix`) with evidence, or blocks the task if the check cannot run. A failing specialist routes its finding to the testing lead. The lead sends a versioned handoff to development. Consultation and repair jobs can take turns during Build. When the builder publishes a revision, testing receives the new version. The attempt record preserves the inputs used for each check.

### Review the technical specification before approving Design

The architect owns technical decisions. Once change-impact, design, and review assignments finish, ADE assigns the documentation writer to consolidate their work. The writer uses the current artifact versions and cites the evidence behind decisions. The approved specification gives the task planner and builders one design to work from.

In **Workflow**, open **Review technical specification**. Start with the decision, scope, and unresolved risks. The document covers architecture and affected consumers, interfaces and data contracts, control flow and failure behavior, tradeoffs, operational plans, and how to verify the expected outcomes. Expand **Supporting artifacts** to inspect the exact source versions. Use **Request changes** on the specification if a contract or pass criterion is unclear.

ADE checks that each required section has content, tracks source versions, and records the specification version in the human design approval. A material source revision requires an updated specification and fresh approval. The reviewer checks whether the prose is specific, the design is sound, and the cited evidence supports each conclusion. The writing rules call for plain, formal English and distinguish proposed checks from executed evidence.

### Follow outcomes and risks from requirements to release

New dashboard projects require end-to-end coverage. For a new CLI project, add `--require-e2e` to `ade start`, `ade create`, or `ade claude`. An existing project can turn it on during Requirements in **Evaluations → End-to-end coverage**. A project started with `ade derive` inherits the parent's setting and records its own outcomes, risks, and tests.

| Stage | What to review |
|---|---|
| Requirements | Check the business goal, the observable outcomes, and what can go wrong. The requirements agent gives each outcome or risk a stable ID. If an item is outside scope, select **Exclude** and record why. A change to that item reopens its scope decision. |
| Design | Confirm what consumers should see during a failure or recovery, and identify where the real workflow can be tested. Use **Reopen requirements** if discovery or design uncovers a new risk. |
| Task plan | Check that every in-scope ID has an end-to-end test. Each test names its starting state, ordered actions, expected observations, independent verifier, owner, environment, and the published files to pin. Open the task-plan artifact to request changes if the mapping is incomplete. |
| Build and Validation | Run the tests against the published versions. Record what the verifier observed in **Evaluations**, together with the environment and run reference. ADE compares each observed JSON value against the expected value in the plan. A failed or blocked scenario stays open. After a fix, rerun the affected scenarios on the new versions. |
| Release | Review the coverage and approve current evidence. Missing, failed, blocked, and stale results block validation and release. |

For an orders pipeline, `OUT-1` could require two orders totaling $120 after the initial deliveries. `RISK-1` could require the same two rows and total after retrying the second delivery. Run both deliveries and the retry against the same database. If a separate reader could see a partial write, inject a failure and check what that reader sees during the write and after rollback. Derive the expected rows from the source orders.

ADE records the results and checks coverage and versions. A human records the external test run, including its reference. ADE has no generic CI or warehouse runner and cannot authenticate an external reference. Pin every published file that can affect the test and identify other inputs, such as an immutable fixture or warehouse snapshot, in the run report. The matrix covers registered outcomes and risks. Finding additional risks still takes review.

### Additional required checks for stateful changes

During design, agree on which scenarios would block approval. In **Evaluations → Required validation**, add the scenarios with their published workspace paths, expected behavior, and required execution environment. For example, a replay test may need the model and orchestration files, a gated run followed by a passing run, and an isolated warehouse with the same write privileges as the deployment.

After the files are published, record the result and run reference against the displayed versions. ADE blocks validation and release while a required check is missing, failed, blocked, or tied to a previous version. Changes to evidence reopen validation and make prior validation and release approvals stale. Withdraw a requirement only when its scope changes. ADE records the reason and preserves the history.

For consumed tables, verify what a separate reader sees during a rebuild and after an interrupted write. Compare the published version with the state record after recovery, including when the recorder fails. The `run_publication_suite` tool illustrates these checks with bundled SQLite code. It does not run the project’s code. Record warehouse or CI evidence separately. Fresh-context and repository bot review can also be required. An authorized human records their results. ADE does not launch review bots or verify external run references.

Final validation approval still belongs to the human. ADE checks that required validation evidence covers current versions before accepting approval or moving to Release. Existing completed projects retain their history. Early scheduling does not start a worker process by itself: managed execution needs a running drive, or an external worker must claim the next task.
