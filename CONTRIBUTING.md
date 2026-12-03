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
