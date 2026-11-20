# Implementation plan

Build a local, single-user agentic data engineering workbench. The ambition is more accepted work per human hour; no productivity multiplier is claimed.

1. Define a complete role catalog, scoped skills, input/output contracts, evaluation rubrics and a machine-readable tool registry.
2. Implement durable project state, questions, immutable artifact versions, batched anchored reviews, human decisions, conservative downstream invalidation and an event record.
3. Implement profile-based routing and a sequential, restartable job runner with bounded revisions and mandatory gates. Allow direct specialist selection without bypassing gates.
4. Implement provider-neutral job packets and completions for external harnesses; OpenAI-compatible and Anthropic API adapters for direct execution. Never silently simulate a live call.
5. Implement bounded repository discovery, metadata inspection and real fixture validation tools. No unrestricted shell, production write, deployment or git tools in the model runtime.
6. Build the local dashboard over the same service as the JSON CLI, including draft inline comments and explicit review submission.
7. Exercise lifecycle, permission failures, stale approvals, review routing, API contracts, and multi-run data correctness using deterministic tests. Document external-integration limits.
8. Package source, examples, architecture, walkthrough, CI, contribution guide and publication instructions. No automatic git commits or publishing.

## Key decisions

- Every specialist remains available; workflow profiles activate only relevant roles.
- Architect coordinates all design sections. Testing lead coordinates validation specialists. Coordinator is the user's conversational entry point.
- Runtime records facts and enforces state; agents interpret, draft and recommend.
- SQLite is the canonical local state. Markdown source and artifacts remain readable/exportable. This replaces a separate git repository per project and avoids accidental commits.
- A versioned workflow.json defines stage ordering, mandatory gates, profiles and revision limits. SQLite holds execution state, not competing workflow definitions.
- Skills are repository-owned runtime assets, not automatically installed in a user's ChatGPT or Claude skill directories.
- Local API supports one trusted human. Model workers use a separate scoped capability and cannot call approval operations.
- No framework can guarantee arbitrary external harness containment. The managed tools enforce restrictions; host-level sandboxing is required for external harnesses with additional tools.

## Acceptance

A clean Python checkout can run tests and a real synthetic incremental validation demo without API keys or third-party packages. The UI can create a project, display artifacts, save comments, submit a review, answer questions and record a version-bound human decision. The CLI sees the identical state. Live model mode requires explicit provider configuration; external harness handoff requires no provider SDK.
