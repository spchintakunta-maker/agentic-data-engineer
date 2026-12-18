# Install ADE and start a project

Use this guide to open an empty local dashboard. If you want to see a complete pipeline change before configuring a model, start with the [orders workshop](../demos/orders-replay/TUTORIAL.md).

## Install and open the dashboard

On macOS or Linux, you’ll need Git, uv, and Python 3.11–3.13. The setup uses Python 3.13 by default. [Tested environments](VERIFICATION.md).

```bash
git clone https://github.com/spchintakunta-maker/agentic-data-engineer.git
cd agentic-data-engineer
uv sync --locked
uv run --locked ade serve
```

Open the address printed in the terminal, usually **http://127.0.0.1:8765**. You should see a Projects page. Leave the server running while you work.

## Run and review

If you use Claude Code, open a second terminal in the same checkout and run:

```bash
uv run --locked ade claude "Explain how the daily orders model gets its input"
```

ADE creates the project and opens Claude Code with the project already selected. Reload the dashboard to see it in **Projects**, then open it to answer questions, review artifacts, and approve stages. The project ID appears under its title. [Start or reopen a project with Claude Code](HARNESSES.md#use-claude-code-with-a-dashboard-project).

To run jobs directly from the dashboard, choose **New project** and [configure a model](HARNESSES.md). For a credential-free run with real SQL, use the scripted workshop. The [project walkthrough](WALKTHROUGH.md) shows how to review artifacts and export results. Dashboard projects track [end-to-end coverage](ORCHESTRATION.md#follow-outcomes-and-risks-from-requirements-to-release) through release. Add `--require-e2e` to enable it when creating a project from the CLI.

## Troubleshooting

| Problem | What to check |
|---|---|
| `uv` is missing | Install uv and reopen your terminal. See the [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/). |
| Python version is unsupported | Use `uv sync --locked --python 3.13`. |
| Port 8765 is busy | Run `uv run --locked ade serve --port 0` and open the address it prints. |
| No projects appear | Confirm the server and CLI use the same `ADE_PROJECTS_ROOT`. The default is `.ade` relative to your working directory. |
| Execution asks for configuration | Set up a runner in the shell that starts the dashboard, then restart the server. |
| A workshop result differs | Keep the stage open and compare the artifact to the tutorial checkpoint. |

## Stop or start fresh

Press **Ctrl+C** in the server terminal. Restart with the same projects directory to see your saved work. To start with an empty workspace while retaining previous results, set `ADE_PROJECTS_ROOT` to a new directory before starting ADE.
