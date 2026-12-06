# ADE concepts

Suppose you need to make an orders pipeline safe to retry. The requirement is simple: running the same batch again must leave the same rows and total revenue.

| Term | How it applies to the orders project |
|---|---|
| Model | The AI service that reads the task and produces a response. A configured provider supplies the model. |
| Agent | A role with a job to do. The SQL builder changes the model, and the reviewer checks the exact version it produced. |
| Skill | Instructions the agent receives for a job, such as how to check a change for duplicate rows. |
| Tool | An operation the runtime permits, such as reading an artifact version or running a bounded fixture check. |
| Orchestration | How ADE assigns work, waits for results, and routes a failed check back to the right role. |
| Coordinator, leads, and specialists | The coordinator tracks the project. Leads organize related work. Specialists perform a specific task, such as inspecting lineage or reviewing SQL. |
| Artifact | A saved result such as a SQL file, design, or test report. A new revision produces another version so a decision can point to what was reviewed. |
| Human approval | Your recorded decision at a checkpoint. Read the evidence before approving. A design change can reopen reviews that depended on that design. |
| Project memory | Questions, decisions, and findings from the current project. |
| Agent long-term memory | Reusable lessons approved by a person and shared within their saved scope. |
| User preferences | Saved guidance for future jobs. Explicit project requirements take precedence. |
| Coding assistant | An external client, such as Codex or Claude Code, that can perform an assigned job and return its result to ADE. |

A scripted worker returns predefined responses for a tutorial. The orders workshop uses these workers so you can reproduce the workflow while running real SQL. A configured model or a coding assistant is needed to work on new tasks.

[Run the workshop](../demos/orders-replay/TUTORIAL.md) · [Read the project workflow](ORCHESTRATION.md) · [Understand reviews and memory](REVIEW_AND_MEMORY.md)
