---
name: e2e-validation-practice
description: "Verify complete business outputs and execution sequences. Use when assigned end-to-end report."
---

# End-to-end report

## Procedure
1. Trace requirements from source to final outputs.
2. Include retries and backfills.
3. Reconcile final entities and totals.
4. Distinguish simulated from live evidence.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A complete run demonstrates the business outcome and reports environment limitations.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
