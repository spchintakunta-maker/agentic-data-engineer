---
name: sql-review-practice
description: "Independently review SQL correctness and maintainability. Use when assigned sql findings."
---

# SQL findings

## Procedure
1. Inspect grain, joins, nulls, timezone boundaries and dedupe.
2. For stateful or publishing changes, request a fresh-context review of the pinned diff, consumer contract, and evidence before the author’s rationale is shared.
3. Distinguish correctness defects from style preferences.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Every blocking finding cites a concrete counterexample or violated contract.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
