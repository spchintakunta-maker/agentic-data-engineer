# Build and publish documentation

MkDocs with the Material theme builds the existing Markdown guides into a searchable site. The build includes the original HTML workshop and its copy buttons. Contributors edit the same files that GitHub readers use.

## Build locally

From the repository root:

```bash
uv run --no-project --with-requirements docs-requirements.txt mkdocs build --strict
uv run --no-project --with-requirements docs-requirements.txt python scripts/check_docs.py --site-dir site
uv run --no-project --with-requirements docs-requirements.txt mkdocs serve
```

Open the URL printed by MkDocs. Follow **Get started → Orders workshop → Browse all four workshop chapters**. Mermaid diagrams load from a versioned CDN asset. The HTML workshop and its styles are included in the build.

## Repository owner setup

- In **Settings → Pages**, choose **GitHub Actions** as the source. Run **Documentation and Pages** on `main` with **publish** enabled. Open the deployment URL and verify the home page, search, and workshop before adding the URL to the GitHub About panel or README.
- Consider enabling Discussions for questions and project showcases. Suitable categories are **Q&A**, **Ideas**, and **Show and tell**. Add the link to the support guide once it is active.
- Enable private vulnerability reporting and verify that the repository shows **Report a vulnerability**. Then update the security policy with that verified destination.
- Suggested issue labels are `bug`, `enhancement`, `documentation`, and `good first issue`. Suggested About topics are `data-engineering`, `ai-agents`, `dbt`, and `data-quality`. Use the synthetic dashboard screenshot for a social preview if suitable.

## Prepare a release

Run the checks in the [contribution guide](../CONTRIBUTING.md). Update package versions and the [changelog](../CHANGELOG.md) together as needed. Build a wheel and source distribution with `uv build`, then install the wheel in a clean environment outside the checkout and confirm the CLI, catalog, skills and dashboard assets are present. Review the archive for private content before publishing. Tag the tested commit and publish release notes after approval.

For an explicit public source ZIP, run `python3 scripts/package_release.py` from the checkout. Keep local workspace databases, credentials, job packets, and private project exports out of published artifacts.
