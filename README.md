# Agentic Data Engineer

ADE is a local workbench for building and reviewing data pipelines with AI agents. Give it a project goal, follow the work in your browser, and review the SQL, test evidence, and design decisions before approving the next stage.

[Quick start](#start-the-workbench) · [Choose a runner](#choose-how-to-run-ade) · [Architecture and stack](docs/DESIGN.md) · [Agent orchestration](docs/ORCHESTRATION.md) · [Documentation index](docs/README.md)

**First time using ADE?** Start with the [orders workshop](demos/orders-replay/tutorial/index.html). Open the HTML file locally. It starts its own dashboard and runs without a model account.

## Start the workbench

From the repository root, with Python 3.11 or newer:

```bash
export ADE_PROJECTS_ROOT="$HOME/ade-projects"
python3 -m ade serve
```

Open [the local dashboard](http://127.0.0.1:8765), choose **New project**, and describe what you want to build. You can create projects and review work before configuring a model. To have an agent execute a job, [choose a runner](#choose-how-to-run-ade).

The server prints its address at startup. Keep it running while using the browser. Set the same projects root in each terminal. A new directory starts empty. To use an existing workspace, point the variable at the directory containing its `state.db`.

To start work in an existing local checkout, run `ade start "Make order retries safe"`. ADE opens a shell in a separate working folder for that project. Run `ade continue` there. You can start another project in a second terminal. [Work on two projects in the same repository](docs/WALKTHROUGH.md#work-on-two-projects-in-the-same-repository)

## See a pipeline failure you can reproduce

Ask ADE to build an orders table from two synthetic deliveries. Then ask it to handle retries. ADE tests the released SQL, finds a $40 overcount, revises the model and checks the result in DuckDB. You review the SQL and evidence at each approval. The workshop uses scripted workers and real dbt runs. [Start the hands-on ADE onboarding project](demos/orders-replay/tutorial/index.html) · [Run the standalone pipeline](demos/orders-replay/README.md)

From the repository root on macOS, open the chapters in your browser with `open demos/orders-replay/tutorial/index.html`. On Linux, use `xdg-open demos/orders-replay/tutorial/index.html`.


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

Create a project in the dashboard and choose **Run until input needed**, or run `ade call '{"action":"drive","project_id":"PROJECT_ID"}'`. CrewAI gets the assigned agent's skills, tools, and project context. The runner claims an eligible assignment, checks each tool call, records the result, and enforces reviews and human approvals. The model setting applies to all managed jobs. The direct runner remains available for existing installations that use the base package.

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
