---
name: sql-builder-practice
description: "Implement SQL according to accepted contracts. Use when assigned sql implementation artifact."
---

# SQL implementation artifact

## Procedure
1. Use repository conventions and target dialect.
2. Implement explicit grain and dedupe.
3. Preserve incremental semantics.
4. Provide tests and assumptions.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
SQL matches accepted contracts and no production execution is attempted.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
