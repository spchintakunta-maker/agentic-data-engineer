# Repository experience implementation report

## Summary

The GitHub README now introduces ADE through an orders replay failure and points readers to a short setup path. The MkDocs build adds searchable guides and renders the original workshop as HTML. The underlying ADE workflow and role permissions are unchanged.

## Checklist and findings

| Area | Original issue | Implementation and verification |
|---|---|---|
| Inventory and baseline | First-time readers had to navigate runtime detail early. Some links opened HTML source. | Inspected the 212-file baseline by directory and reviewed runtime entry points, asset packaging, generated contracts, docs, tutorials, and CI. The baseline ran 87 tests with two optional CrewAI tests skipped. |
| README and guides | Setup, runner examples, and explanations overlapped. | Rewrote the product overview, added setup and concepts guides, and kept integration detail in the integration guide. |
| Architecture and catalog | One long role table made specialists hard to find. | Grouped by phase in the generator and documented persistence and worktree tradeoffs. Regenerated and validated catalogs. |
| Workshop and navigation | Readers on GitHub landed on raw HTML and chapters lacked previous links. | Added a Markdown entry point with a browser-only retry explanation. Published output copies the original HTML, adds search and navigation to the guides, and keeps each chapter's commands and links. |
| Community | Bug and documentation reporting paths were vague. | Added support guidance, issue forms, a PR template, and a private-contact path. |
| Packaging and checks | The public ZIP omitted the referenced workshop. Wheel and documentation checks were missing in CI. | Added an explicit workshop allowlist and CI checks for catalog drift, wheel installation, docs and relative navigation. |
| Final verification | The previous report cited a smaller suite and lacked current package evidence. | All 87 tests passed in the project environment. The catalog checks passed and the evaluator validated nine cases without calling a model. The wheel installed cleanly outside the checkout and served its dashboard assets. The strict site build and link checks passed. |

## Files

- **Added:** `SUPPORT.md`, `demos/README.md`, `docs/GETTING_STARTED.md`, `docs/CONCEPTS.md`, `docs/js/diagrams.js`, `mkdocs.yml`, `docs-requirements.txt`, `scripts/docs_site.py`, `scripts/check_docs.py`, the documentation workflow, three issue forms, and the PR template.
- **Modified:** root README and contributor, security, changelog and agent instructions. Updated the documentation index, workflow walkthrough, architecture, agent template and generated catalog, integrations, review and memory, verification, and publishing guides. Updated the orders demo readmes and navigation. Changed the catalog generator, release packager, CI, and ignored site output.
- **Consolidated:** moved onboarding and runner guidance out of the README into the existing integration guide and new setup and concept guides. Preserved technical guides, source diagrams, and runtime contracts. No tracked files moved or deleted.
- **Visuals:** added a README workflow and a lesson approval diagram. Reused the actual synthetic-orders dashboard screenshot. The existing interactive workshop is the hosted copy's source.

## Reproduced outputs

- Initial build produced two orders totaling $120.
- Retry validation recorded $160 before the fix and $120 after it.
- Metadata discovery found the declared seed parent and the independent DuckDB query observed two distinct order IDs.
- Correction evidence recorded a stale overwrite at $120 before the fix and preserved $125 after it.
- The walkthrough ran in a clean lab on macOS with Python 3.13.7. The site build included all six HTML workshop pages and a search index. The Markdown and HTML checks covered repository links and built pages. The four documented external endpoints returned HTTP 200 during the link audit. The working files had no matches for the common credential formats checked.

## Remaining limits and owner actions

The site is locally built. Browser rendering across devices, public Pages deployment, GitHub-hosted CI, live-model quality, Docker Compose and a separate Linux installation have not been verified in this change. The external URL check and credential pattern scan were local and are not continuous checks.

The repository's Git metadata was read-only, so work remained on the checked-out branch without a commit. To publish, use the owner steps in the [publishing guide](../docs/PUBLISHING.md). Enable Pages and verify the result before adding a public link. Discussions, private reporting, repository metadata and the social image are owner options described in the same guide.
