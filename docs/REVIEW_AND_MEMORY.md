# Reviews, decisions and memory

## Review state

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Submitted: Human submits batch
    Submitted --> Addressed: Owner returns response and evidence
    Addressed --> Resolved: Human confirms resolution
    Addressed --> Submitted: New follow-up review
```

Follow-up is a new review/comment record; the original submission is immutable. The UI displays historical quotations even when a newer artifact removes the text. Diff display is a simple changed-region comparison, not a semantic code diff.

Unsaved comment text is kept in browser tab session storage. **Save draft comment** persists an anchored comment to SQLite. **Submit review** routes the accumulated batch. Typed text alone is not persisted across devices or available in the CLI; saved draft comments are. Submitted comments cannot be silently closed by an agent.

Stage decisions preserve the human's words. Requirements, design, task plan, validation/dev-run evidence, and release need explicit approval. The evaluator's pass is not a substitute. Original instructions asked for one commit per agent and also no commits without permission; this implementation chooses immutable run/artifact records and no automatic commits.

## Memory ownership

| Scope | Content | Writer/maintainer | Reader |
|---|---|---|---|
| Invocation context | Task, selected contracts, assigned feedback, relevant evidence | Runtime context assembler | Active agent |
| Project record | Original questions, answers, decisions, tool results, versions | Runtime automatically; artifact writer organizes | Scoped agents and human |
| Shared project contracts | Grain, keys, interfaces, ownership, accepted semantics | Architect and section owners | Relevant agents |
| Reusable lesson | Narrow improvement, scope, source, counterexample | Retro proposes; human decides | Matching agent roles |
| Agent/skill definition | Reusable instructions and procedures | Maintainer through reviewed source change | Runtime |

The coordinator retrieves and communicates memory; it is not the sole writer and does not decide which lessons become permanent policy. The documentation writer summarizes without overwriting source records. A project cannot close with undecided lesson proposals.

## Applicability and conflicts

Current project requirements override older lessons. An applicable lesson is guidance with provenance, not an unquestionable fact. Ask about conflicting business definitions. Avoid promoting project-specific table names, temporary incidents, credentials or personal data into shared memory.

v0.1 retrieves lessons by exact agent scope or `all`. Framework tags, semantic retrieval, lesson expiry/revocation, explicit version replacement and automated benchmark-enforced promotion are documented extensions. Do not assume they already exist.
