---
name: reconciliation-practice
description: "Compare source and target against explicit tolerances. Use when assigned reconciliation report."
---

# Reconciliation report

## Procedure
1. Align scope and time boundaries.
2. Compare counts, sums and record-level differences.
3. Account for legitimate filtering and late data.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Equal totals with wrong record identities are not accepted as sufficient proof.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
