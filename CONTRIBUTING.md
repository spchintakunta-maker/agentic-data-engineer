# Contributing

Use Python 3.11+ and work from the source checkout. No runtime dependencies are needed for the bundled local workflow. Make a small, reviewable change with a concrete acceptance case.

Run:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/validate_catalog.py
python3 scripts/evaluate.py
```

For agent changes, update the catalog generator, regenerate, and add raw regression cases. Keep holdout labels out of live model context. New tools need schemas, runtime permission checks, limits, failure behavior and negative tests. New providers need mock wire-protocol tests and should keep secrets out of events.

Document what was actually tested, where evidence is simulated, and any external setup still required. Do not add live production data, private source excerpts, API keys, job packets or `.ade/` state to pull requests. Do not weaken gate checks to make a failing test pass.
