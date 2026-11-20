---
name: incremental-validation-practice
description: "Verify incremental loads and partition preservation over repeated runs. Use when assigned incremental scenario report."
---

# Incremental scenario report

## Procedure
1. Test initial load, inserts, updates, deletes and late arrivals.
2. Compare with an independent full expected result.
3. Verify partition placement and untouched history.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Identical reruns, late historical updates and unaffected partitions are all asserted.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
