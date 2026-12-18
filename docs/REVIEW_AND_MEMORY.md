# Reviews, decisions and memory

[Documentation index](README.md) · [Project home](../README.md)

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

Stage decisions preserve the human's words. Requirements, design, task plan, validation, and release need explicit approval. ADE records the artifact version and evidence so reviewers can trace a decision back to the relevant run.

## Read the project record

The artifact writer puts the result, the next decision, and the evidence that could change it at the top. Open the linked artifact version or run to check the claim. A failed, blocked, or unverified check belongs before the background.

For the orders workshop, a useful opening would say “Approve SQL v2 for batch retries. The test expected two orders and $120 after replay. SQL v1 returned three orders and $160. SQL v2 returned two orders and $120. This run covers duplicate delivery only.” The record would link both test reports and put reproduction steps below that summary.

In **Workflow**, use the artifact links beside the stage approval. In **Evaluations**, compare the recorded outcomes and open their reports.

## Give feedback on the ADE process

During an active project, open **Workflow → Talk to your coordinator** for feedback about how the team worked. For example: “The SQL reviewer asked me to confirm the replay key twice after I had already approved it.” ADE records the message and queues a coordinator assignment. For feedback on a particular line of SQL, use the versioned artifact review instead.

Entering the retro stage queues a retro assignment if one is missing. The retro agent receives the project's coordinator messages, attempt records and approvals. It can read artifacts, write a retrospective and propose a lesson with evidence and exceptions.

For the repeated question, a useful lesson for the SQL reviewer might be “Read the approved key decision before asking again. Reopen the question if the schema or requirement changed.” Review the proposal in **Agent long-term memory**. An approved lesson enters future matching attempts. To see whether it helped, repeat the scenario and check both outcomes: the reviewer reuses the recorded answer on unchanged input and asks for clarification when the key changes. ADE does not currently run this comparison automatically. Changes to shared skills, routing rules or tools require a reviewed repository change and regression tests.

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

Open **User preferences** or **Agent long-term memory** in the local workbench sidebar. Each item applies to all projects or one selected project, and to all agents or one role. Disable a preference to stop using it. Review a lesson to edit its text, change its scope, approve, reject or defer it. Only approved lessons reach matching agents. Changes apply to future attempts. The Evidence tab shows the settings included in an issued packet.

The store serves one local user. Project questions, answers, technical decisions and approvals stay in their project. A shared lesson carries the text, evidence and exceptions recorded on that lesson. Review these fields before approving it across projects.

Open a project, choose **Agents**, then open a role to see its jobs, questions and answers, decisions, evidence and artifacts. Each job has a workflow stage. For example, several roles can work during requirements. Human stage approvals appear in the project overview. In **Artifacts**, choose a version and click **Download this version** to save the original content. Generated files keep their extension.

## How a lesson becomes reusable

```mermaid
flowchart TD
    Evidence["Project decisions and evidence"] --> Proposal["Agent proposes a lesson"]
    Proposal --> Review{"Human reviews it"}
    Review -->|Approve| Shared["Future attempts receive it within scope"]
    Review -->|Reject| History["Decision stays in history"]
```

The project keeps the original evidence. Approval allows a scoped lesson to inform future jobs.
