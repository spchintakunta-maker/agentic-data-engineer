---
name: sql-design-practice
description: "Design SQL transformations and incremental semantics per DAG task. Use when assigned sql task design section."
---

# SQL task design section

## Procedure
1. Define task input and output schemas.
2. Specify dedupe ordering, joins, windows and time zones.
3. Define late-arrival and delete behavior.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Tie-breaking is deterministic and incremental logic has an independently testable contract.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
