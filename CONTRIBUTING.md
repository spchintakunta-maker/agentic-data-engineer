# Contributing

Use uv from the source checkout. The default development interpreter is Python 3.13. ADE supports Python 3.11 through 3.13.

```bash
uv sync --locked --all-extras
uv run --locked --all-extras python -m unittest discover -s tests -v
uv run --locked --all-extras python scripts/validate_catalog.py
uv run --locked --all-extras python scripts/evaluate.py
```

To change a direct dependency, edit its version in `pyproject.toml`, run `uv lock`, and review both files together. To update a transitive dependency within its allowed range, run `uv lock --upgrade-package PACKAGE`. Run the checks above against the resulting lockfile.

For agent changes, update the catalog generator, regenerate, and add raw regression cases. Keep holdout labels out of live model context. New tools need schemas, runtime permission checks, limits, failure behavior and negative tests. New providers need mock wire-protocol tests and should keep secrets out of events.

Document what was actually tested, where evidence is simulated, and any external setup still required. Do not add live production data, private source excerpts, API keys, job packets or `.ade/` state to pull requests. Do not weaken gate checks to make a failing test pass.

## Your first contribution

1. Search the [issue tracker](https://github.com/spchintakunta-maker/agentic-data-engineer/issues). Fixing an unclear instruction or adding a regression case for a reported bug is a good starting point.
2. Fork the repository on GitHub, clone your fork, and create a topic branch. Follow the setup and checks above.
3. For a larger change, open an issue first with the problem, a concrete example, and the proposed behavior.
4. In your pull request, explain why the change is needed, what you verified, and any limitations. Add screenshots for visible changes.

## Where to make changes

| Change | Starting point |
|---|---|
| Documentation | Use the [documentation index](docs/README.md). Build and check the site before submitting changes to navigation. |
| Workshop or demo | Use the [demo catalog](demos/README.md). Include synthetic inputs, expected output, and repeatable steps. |
| Agent or skill | Start with the [agent template](docs/AGENT_TEMPLATE.md). Edit the source definition and regenerate catalogs. |
| Model or tool integration | Follow the [integration guide](docs/HARNESSES.md) and [tool reference](docs/TOOLS.md). Exercise denied access and failure paths. |
