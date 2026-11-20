---
name: config-builder-practice
description: "Add minimal framework-compliant configuration. Use when assigned configuration artifact."
---

# Configuration artifact

## Procedure
1. Read existing examples and schema.
2. Add only required keys.
3. Validate references and defaults.
4. Explain behavior changes.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Unknown keys and broken dataset references are caught before review.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
