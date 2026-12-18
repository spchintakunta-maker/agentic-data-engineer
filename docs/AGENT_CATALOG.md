# Agent catalog

Find a role by the kind of work it does. Each role page lists its responsibilities, parent, skills, and tools. The runner loads the assigned role and its declared skills for each job.

[Agent orchestration](ORCHESTRATION.md) · [How to add a role](AGENT_TEMPLATE.md)

## Coordination and support

| Agent | Parent | Responsibility |
|---|---|---|
| [coordinator-agent](../agents/coordinator-agent.md) | Human | Translate user goals and feedback into the smallest complete workflow |
| [requirements-agent](../agents/requirements-agent.md) | coordinator-agent | Establish measurable scope and business acceptance criteria |
| [architecture-review-agent](../agents/architecture-review-agent.md) | coordinator-agent | Independently assess design consistency and trade-offs |
| [security-review-agent](../agents/security-review-agent.md) | coordinator-agent | Review permission and data-exposure risks |
| [artifact-writer-agent](../agents/artifact-writer-agent.md) | coordinator-agent | Put the developer’s next decision and the evidence for it at the top of the project record |
| [documentation-writer-agent](../agents/documentation-writer-agent.md) | coordinator-agent | Write concise technical documentation and human review packets |
| [traceability-agent](../agents/traceability-agent.md) | coordinator-agent | Map requirements to implementation and evidence |
| [evaluation-agent](../agents/evaluation-agent.md) | coordinator-agent | Assess each role against fixed criteria and provide actionable feedback |
| [retro-agent](../agents/retro-agent.md) | coordinator-agent | Propose improvements from project evidence |
| [regression-evaluation-agent](../agents/regression-evaluation-agent.md) | coordinator-agent | Test proposed agent and skill changes before promotion |
| [analyst-agent](../agents/analyst-agent.md) | coordinator-agent | Interpret validated outputs within their evidentiary limits |

## Discovery

| Agent | Parent | Responsibility |
|---|---|---|
| [discovery-lead-agent](../agents/discovery-lead-agent.md) | coordinator-agent | Coordinate discovery and reconcile evidence across domains |
| [code-discovery-agent](../agents/code-discovery-agent.md) | discovery-lead-agent | Find implementation patterns and relevant repository evidence |
| [metadata-discovery-agent](../agents/metadata-discovery-agent.md) | discovery-lead-agent | Discover assets and contracts without reading data rows |
| [business-discovery-agent](../agents/business-discovery-agent.md) | discovery-lead-agent | Find authoritative business definitions and semantic ambiguity |
| [environment-discovery-agent](../agents/environment-discovery-agent.md) | discovery-lead-agent | Identify dialects, frameworks and execution constraints |

## Architecture

| Agent | Parent | Responsibility |
|---|---|---|
| [change-impact-agent](../agents/change-impact-agent.md) | architect-agent | Identify effects of proposed changes and review feedback |
| [architect-agent](../agents/architect-agent.md) | coordinator-agent | Lead the integrated technical design across all sections |
| [data-model-design-agent](../agents/data-model-design-agent.md) | architect-agent | Design entities, grains, keys and schema evolution |
| [sql-design-agent](../agents/sql-design-agent.md) | architect-agent | Design SQL transformations and incremental semantics per DAG task |
| [python-design-agent](../agents/python-design-agent.md) | architect-agent | Design Python task logic and interfaces |
| [dag-design-agent](../agents/dag-design-agent.md) | architect-agent | Design dependencies, schedules, retries and backfills |
| [integration-design-agent](../agents/integration-design-agent.md) | architect-agent | Define upstream and downstream contracts |
| [governance-design-agent](../agents/governance-design-agent.md) | architect-agent | Define ownership, access, retention and audit requirements |
| [pii-design-agent](../agents/pii-design-agent.md) | architect-agent | Design handling of sensitive fields and identity data |
| [cost-design-agent](../agents/cost-design-agent.md) | architect-agent | Estimate resource costs and scaling constraints |
| [operations-design-agent](../agents/operations-design-agent.md) | architect-agent | Design observability and recovery |
| [cross-team-design-agent](../agents/cross-team-design-agent.md) | architect-agent | Coordinate explicit external dependencies |
| [validation-design-agent](../agents/validation-design-agent.md) | architect-agent | Define independent acceptance and validation strategy |
| [migration-design-agent](../agents/migration-design-agent.md) | architect-agent | Design schema migrations, historical corrections and rollback |

## Development

| Agent | Parent | Responsibility |
|---|---|---|
| [development-lead-agent](../agents/development-lead-agent.md) | coordinator-agent | Coordinate implementation and communicate directly with the architect |
| [workflow-planner-agent](../agents/workflow-planner-agent.md) | development-lead-agent | Select stages and specialists appropriate to the task |
| [task-planner-agent](../agents/task-planner-agent.md) | development-lead-agent | Break an accepted design into reviewable implementation tasks |
| [sql-builder-agent](../agents/sql-builder-agent.md) | development-lead-agent | Implement SQL according to accepted contracts |
| [python-builder-agent](../agents/python-builder-agent.md) | development-lead-agent | Implement bounded Python transformations |
| [dag-builder-agent](../agents/dag-builder-agent.md) | development-lead-agent | Implement orchestration from accepted task contracts |
| [config-builder-agent](../agents/config-builder-agent.md) | development-lead-agent | Add minimal framework-compliant configuration |
| [integration-builder-agent](../agents/integration-builder-agent.md) | development-lead-agent | Implement adapters and contract boundaries |
| [migration-builder-agent](../agents/migration-builder-agent.md) | development-lead-agent | Implement reviewed migration and backfill plans |
| [sql-review-agent](../agents/sql-review-agent.md) | development-lead-agent | Independently review SQL correctness and maintainability |
| [python-review-agent](../agents/python-review-agent.md) | development-lead-agent | Independently review Python correctness and safety |
| [dag-review-agent](../agents/dag-review-agent.md) | development-lead-agent | Review orchestration and operational correctness |
| [config-review-agent](../agents/config-review-agent.md) | development-lead-agent | Review configuration semantics and references |

## Testing and validation

| Agent | Parent | Responsibility |
|---|---|---|
| [testing-lead-agent](../agents/testing-lead-agent.md) | coordinator-agent | Coordinate specialist checks and aggregate evidence |
| [schema-validation-agent](../agents/schema-validation-agent.md) | testing-lead-agent | Verify schema and compatibility contracts |
| [profiling-agent](../agents/profiling-agent.md) | testing-lead-agent | Measure bounded synthetic or approved data samples |
| [data-quality-agent](../agents/data-quality-agent.md) | testing-lead-agent | Verify grain, domain values and business rules |
| [cross-table-validation-agent](../agents/cross-table-validation-agent.md) | testing-lead-agent | Verify relationships and join correctness |
| [reconciliation-agent](../agents/reconciliation-agent.md) | testing-lead-agent | Compare source and target against explicit tolerances |
| [incremental-validation-agent](../agents/incremental-validation-agent.md) | testing-lead-agent | Verify incremental loads and partition preservation over repeated runs |
| [recovery-validation-agent](../agents/recovery-validation-agent.md) | testing-lead-agent | Verify reruns, partial failures and backfill recovery |
| [unit-testing-agent](../agents/unit-testing-agent.md) | testing-lead-agent | Verify isolated SQL and Python task behavior |
| [integration-testing-agent](../agents/integration-testing-agent.md) | testing-lead-agent | Verify task and adapter boundaries |
| [e2e-validation-agent](../agents/e2e-validation-agent.md) | testing-lead-agent | Verify complete business outputs and execution sequences |
| [performance-validation-agent](../agents/performance-validation-agent.md) | testing-lead-agent | Validate cost and performance assumptions |
| [privacy-validation-agent](../agents/privacy-validation-agent.md) | testing-lead-agent | Validate privacy controls and access boundaries |
