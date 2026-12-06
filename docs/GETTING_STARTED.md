# Install ADE and start a project

Use this guide to open an empty local dashboard. If you want to see a complete pipeline change before configuring a model, start with the [orders workshop](../demos/orders-replay/TUTORIAL.md).

## Install and open the dashboard

You need Git, Python 3.11 through 3.13, and uv. The project defaults to Python 3.13. These shell commands are for macOS or Linux. See [verification](VERIFICATION.md) for tested environments.

```bash
git clone https://github.com/spchintakunta-maker/agentic-data-engineer.git
cd agentic-data-engineer
uv sync --locked
uv run --locked ade serve
```

Open the loopback address printed in the terminal, usually **http://127.0.0.1:8765**. You should see a Projects page. Choose **New project** and enter a result you want, such as “Explain how the daily orders model gets its input.”

## Run and review

The dashboard can create a project and show saved data without a model account. For agent execution on your own project, choose a model or coding assistant in the [integration guide](HARNESSES.md). For a credential-free run with real SQL, use the scripted workshop.

Once your runner is ready, follow the [project walkthrough](WALKTHROUGH.md) to run work, review artifacts, and export results.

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
