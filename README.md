# Agentic Data Engineer

ADE is a data engineering workbench you run on your computer. It includes a command-line tool, a local web server, and agents that help you investigate data, change pipelines, and test the results.

## What you get

- **A browser dashboard for your projects.** Run `ade serve` to start the local server, then open the address it prints (normally `http://127.0.0.1:8765`). Select a project to see which agent did the work, inspect its SQL and test results, answer questions, or approve a change.
- **A project shell for working with code.** From your pipeline checkout, `ade start "Your goal"` opens a separate working folder on its own Git branch. Run `ade continue` to work until the project needs your input. The CLI and dashboard share the same project history.
- **Agents that build, review, and test.** The coordinator and leads assign the work. When a reviewer finds a problem, the builder can revise the code and validation can run again. You can follow each attempt in the dashboard.
- **A local record of the work.** ADE saves questions, answers, decisions, and artifact versions in SQLite. Reopen the project later to see why a change was made or export its code and review evidence.

For example, ask **“Can we retry yesterday’s orders without counting revenue twice?”** In the orders workshop, replaying one delivery raises revenue from $120 to $160. The testing agent flags the extra $40, the builder revises the SQL, and the next run comes back at $120. You can inspect both versions and their actual rows before approving the fix.

**[Try the orders workshop](#try-the-orders-workshop)** · **[Use ADE on your own project](#start-the-workbench)** · **[Read the full documentation](docs/README.md)**

![ADE dashboard showing the SQL reviewer requesting a revision and the builder making a second attempt](docs/images/orders-build.jpg)

*Build history from the orders workshop. Select an agent’s artifact to inspect the version it produced on that attempt.*

## Try the orders workshop

Start here to learn ADE without a model account. The workshop uses scripted agents for repeatable decisions and runs real SQL with dbt and DuckDB. The guide includes setup, copyable commands, and the artifacts to review at each step.

| Tutorial | What you’ll do |
|---|---|
| 1. Build a pipeline from scratch | Turn two CSV deliveries into an orders table. Check the rows and approve the first release. |
| 2. Make retries safe | Reproduce a double count, follow the fix from testing back to development, and verify the total. |
| 3. Investigate a report | Trace the orders table to its source in dbt metadata, then query DuckDB to check whether the order IDs are unique. |
| 4. Handle late corrections | Change a $40 order to $45 and verify that an older delivery can’t undo the correction. |

**Open the interactive guide locally.** If you’re new to the repository, download it first.

```bash
git clone https://github.com/spchintakunta-maker/agentic-data-engineer.git
cd agentic-data-engineer
```

From the repository root, open the workshop index in your browser and choose **Set up your workbench**.

```bash
python3 -c 'from pathlib import Path; import webbrowser; webbrowser.open(Path("demos/orders-replay/tutorial/index.html").resolve().as_uri())'
```

Prefer to inspect the example first? [Browse the dataset and standalone dbt pipeline](demos/orders-replay/README.md).

## Start the workbench

From the ADE repository root, use Python 3.11 or newer to start the dashboard server. The first line chooses where ADE will save your projects.

```bash
export ADE_PROJECTS_ROOT="$HOME/ade-projects"
python3 -m ade serve
```

Open [the local dashboard](http://127.0.0.1:8765), choose **New project**, and describe what you want to build. You can create projects and review work before configuring a model. To have an agent execute a job, [choose a runner](#choose-how-to-run-ade).

Keep the server terminal open while using the dashboard. Press Ctrl+C to stop it. Restart it with the same projects root to see your saved work. Set the same projects root in each terminal. A new directory starts empty. To use an existing workspace, point the variable at the directory containing its `state.db`.

To start work in an existing local checkout, run `ade start "Make order retries safe"`. ADE opens a shell in a separate working folder for that project. Run `ade continue` there. You can start another project in a second terminal. [Work on two projects in the same repository](docs/WALKTHROUGH.md#work-on-two-projects-in-the-same-repository)

## How a project moves through ADE

| Stage | What you can inspect |
|---|---|
| Requirements and discovery | The coordinator collects questions. Discovery specialists inspect code, metadata, business rules, and the environment. |
| Design and planning | The architect assesses the impact on existing assets and produces a design. After approval, the development lead coordinates the task plan. |
| Build and validation | Builders produce versioned artifacts. Reviewers and validation specialists record findings. Routine fixes return to development. A design change reopens approval. |
| Release and retrospective | You review the release evidence. The retro agent can propose a lesson for use on future projects. |

[Reusable task templates](docs/ORCHESTRATION.md#optional-task-templates) · [How CrewAI tasks share context and how to connect MCP](docs/HARNESSES.md#crewai-and-task-context)

ADE runs one job at a time per project. The coordinator and leads choose specialists using the profile as a starting template. The task planner can assign a builder and a dependent reviewer. A reviewer can request a fix against a specific artifact version. When the reviewer submits the finding, ADE reopens the builder’s assignment. [Follow a request from intake to release](docs/ORCHESTRATION.md#from-your-request-to-the-release-summary) · [Browse the 56 agent roles](docs/AGENT_CATALOG.md)

## Choose how to run ADE

From the ADE checkout, use [uv](https://docs.astral.sh/uv/getting-started/installation/) to install the versions recorded in `uv.lock`. This creates a local `.venv` with ADE, CrewAI, and MCP.

```bash
uv sync --locked --all-extras
source .venv/bin/activate
export ADE_PROJECTS_ROOT="$HOME/ade-projects"
ade --help
```

For the dashboard and CLI alone, use `uv sync --locked`. To install one integration, add `--extra crewai` or `--extra mcp`. You can also run `uv run --locked --all-extras ade serve` without activating the environment.

Use `ade create` to start a project from a goal. Use `ade continue` with the project ID to work until ADE needs your input. Use `ade approve` to record your decision after reviewing the evidence. The [first project guide](docs/WALKTHROUGH.md) shows each command.

Set the same projects root in each terminal so the UI and CLI see the same projects. To let discovery tools read a pipeline repository, set `ADE_SOURCE_ROOT` to its absolute path.

| How you work | Who executes the job | Where you select the model |
|---|---|---|
| Local dashboard | You create projects, answer questions, and review work | No model needed for these actions |
| Managed run | CrewAI runs the assigned ADE role, one job at a time | Set the model in ADE's environment |
| Existing Claude Code or Codex session | Your session reads the ADE assignment and returns its work through the CLI | Select the model in your harness |
| Direct API run | ADE's original tool loop executes each job | Set `ADE_RUNNER=direct` and use the same provider settings |

### Run with CrewAI

For a running LiteLLM gateway, configure the shell that starts ADE:

```bash
export ADE_RUNNER=crewai
export ADE_PROVIDER=openai-compatible
export ADE_ENDPOINT=http://127.0.0.1:4000/v1/chat/completions
export ADE_MODEL=your-gateway-model-alias
ade serve
```

Replace the alias with one configured on your gateway. Set `ADE_API_KEY` privately if the endpoint requires a key. For Anthropic's API, set `ADE_PROVIDER=anthropic`, unset `ADE_ENDPOINT` to use the Anthropic default, and supply an Anthropic model ID and API key. Restart the dashboard server after changing these settings.

Create a project in the dashboard and choose **Run until input needed**, or use `ade continue` inside the project shell. CrewAI gets the assigned agent's skills, tools, and project context. The runner claims an eligible assignment, checks each tool call, records the result, and enforces reviews and human approvals. The model setting applies to all managed jobs. The direct runner remains available for existing installations that use the base package.

### Run inside Claude Code or Codex

Start the harness from a terminal where `ade --help` works. You can open it in your pipeline repository. For example, ask:

> Use the ADE CLI to list my projects. For the project I choose, request its next job. Do the assigned work in this session using the worker bridge, submit the result, and stop when ADE needs my input.

The CLI calls behind that request look like this:

```bash
ade call '{"action":"list"}'
ade call '{"action":"handoff","project_id":"PROJECT_ID"}' > job-packet.json
echo '{"action":"tool","name":"list_artifacts","arguments":{}}' | ade worker job-packet.json
```

Keep the packet local. It contains the job's lease. The harness sends a `complete` request to the same worker command with its result. The packet lists the allowed tools and required completion fields. ADE model credentials are optional for this workflow. If you ask the harness to launch `drive` instead, ADE uses its configured model. See the [worker protocol and provider settings](docs/HARNESSES.md).

### What happens to memory?

Both paths receive the same ADE job context. Project answers, decisions and evidence stay in the project record. User preferences and approved lessons apply according to their saved scopes. SQLite remains the source for these records. This migration uses CrewAI for execution. Semantic recall with LanceDB or ChromaDB and automatic lesson promotion are separate changes.

## Explore the project

| If you want to… | Start here |
|---|---|
| Review an artifact, answer a question, or export a project | [First-project walkthrough](docs/WALKTHROUGH.md) |
| Understand the stack, storage layout, and execution boundaries | [Technical design](docs/DESIGN.md) |
| See what a worker can read, write, or execute | [Tool reference](docs/TOOLS.md) |
| Find a guide or a source file | [Documentation index](docs/README.md) |
| Run checks or contribute a change | [Contribution guide](CONTRIBUTING.md) |

ADE is a single-user local application. Managed tools read an explicitly selected source repository and write generated files to the project workspace. Production warehouse runs require an external environment. A harness with its own shell or file tools also needs its own access controls. [Security](SECURITY.md) · [Verification and limitations](docs/VERIFICATION.md) · [MIT license](LICENSE)
