---
name: cross-table-validation-practice
description: "Verify relationships and join correctness. Use when assigned cross-table report."
---

# Cross-table report

## Procedure
1. Check orphan keys and unmatched rows.
2. Measure join amplification.
3. Verify reference-table grain and temporal joins.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A non-unique dimension causing fanout fails validation.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
