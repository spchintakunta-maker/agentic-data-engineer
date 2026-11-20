---
name: metadata-discovery-practice
description: "Discover assets and contracts without reading data rows. Use when assigned dataset evidence map."
---

# Dataset evidence map

## Procedure
1. Inspect metadata fixtures or approved catalog exports.
2. Record schema, owner, lineage and freshness provenance.
3. Identify missing metadata.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
No data-row query is used and stale or missing metadata is not presented as authoritative.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
