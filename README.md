# Agentic Data Engineer

ADE is a local workbench for data engineering changes. Give it a task, such as making an orders pipeline safe to retry. Follow the work in the browser, review the SQL and test evidence, and approve the changes you want to keep.

[Quick start](#start-the-workbench) · [Orders workshop](demos/README.md) · [Documentation](docs/README.md) · [Community](#community-and-contributions)

## Why ADE

A pipeline change involves more than writing SQL. You need to know what depends on the pipeline, whether the fix works on replay, and why someone approved it. ADE keeps the assignments, generated files, test results, and review decisions together so you can follow a change from request to release.

ADE is for data engineers working on pipeline changes in a local checkout. You can start with the scripted workshop before setting up a model or coding assistant.

## See ADE in action

In the orders workshop, replaying a batch duplicates a $40 order and increases revenue from $120 to $160. Validation records the failure. The builder revises the SQL, the next test confirms $120, and you review the evidence before approving release.

![ADE Evaluations showing the failed SQL v1 retry at $160 and the passing SQL v2 retry at $120](docs/images/orders-build.jpg)

The dashboard links each result to its report. The screenshot shows a scripted run of the workshop SQL in DuckDB. The hands-on exercises use dbt and DuckDB. [Explore the workshop](demos/orders-replay/TUTORIAL.md) · [Download the dashboard walkthrough](demos/orders-replay/tutorial/workshop-preview.webm).

## How a project moves through ADE

```mermaid
flowchart TD
    Request["You describe a change"] --> Plan["Agents inspect dependencies and propose a design"]
    Plan --> Build["After approval, agents build and test"]
    Build --> Review{"Evidence ready for review?"}
    Review -->|Fix needed| Build
    Review -->|Ready| Release["You review and approve release"]
```

The coordinator and leads assign the work. Agents run one job at a time per project. Human approval records a decision, and deployment happens outside ADE. [Read the detailed workflow](docs/ORCHESTRATION.md).

## Start the workbench

From the ADE repository root, with Git, uv and Python 3.11 through 3.13:

```bash
uv sync --locked
uv run --locked ade serve
```

Open the address printed in the terminal, usually **http://127.0.0.1:8765**. If you use Claude Code, run `uv run --locked ade claude "Make order retries safe"` in a second terminal. ADE creates the project and opens Claude Code for it. Use the dashboard to review the work and make decisions. [Full setup and first project](docs/GETTING_STARTED.md).

## What you can do

- Inspect project stages, questions, and run history from the dashboard.
- Review generated SQL and other artifacts by version, then request changes or approve the work.
- Work in a separate Git worktree for each project started in a repository.
- Resume projects and inspect decisions saved locally in SQLite.
- Use a configured model or hand off jobs to an external coding assistant.

[Learn the concepts](docs/CONCEPTS.md) · [Choose how to run ADE](docs/HARNESSES.md) · [Read the technical design](docs/DESIGN.md)

## Project maturity

ADE is an early, single-user local workbench. The verification report distinguishes automated tests, synthetic workshops, mocked integrations, and outstanding live-model or production checks. [Verification and limitations](docs/VERIFICATION.md).

## Community and contributions

Use GitHub Issues to ask a question, report a bug or broken link, suggest a feature, or share what you built. Contributions to documentation, examples, tests, and code are welcome. For a suspected vulnerability, follow the private-contact guidance in the security policy.

[Support and feedback](SUPPORT.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## License

[MIT](LICENSE)
