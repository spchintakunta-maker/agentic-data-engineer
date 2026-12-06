# Repository instructions

Build a local, harness-neutral data engineering workbench. Keep runtime facts separate from model claims. Never claim a hosted model or warehouse integration was tested without evidence.

- Preserve the full agent hierarchy and scoped skill loading.
- Use `scripts/build_catalog.py` for generated role definitions; regenerate the registry and catalog together.
- Keep CLI and browser actions on the same service boundary.
- Human approvals must not be exposed as managed model tools.
- Run `python3 -m unittest discover -s tests -v` and `python3 scripts/validate_catalog.py` after relevant changes.
- Add meaningful negative cases for permissions, state transitions and data correctness.
- Keep public package contents synthetic; exclude `.ade/`, credentials, packets and private project exports.
- Do not commit, push or deploy unless the user explicitly asks.

Use plain English. Explain the reader's goal before the steps, define unfamiliar terms, and show expected results. Keep setup in the getting-started guide and link to it from other pages. Use synthetic examples and identify scripted, mocked, and live runs. When moving a page, update its links, navigation, and publishing checks. Add screenshots only from real application views with synthetic data.
