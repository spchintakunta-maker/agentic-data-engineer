---
name: testing-lead-practice
description: "Coordinate specialist checks and aggregate evidence. Use when assigned coverage and validation summary."
---

# Coverage and validation summary

## Procedure
1. Select applicable specialists.
2. Map requirements to checks.
3. Record passed, failed, blocked and not-applicable outcomes.
4. Never infer execution from code inspection.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Missing execution remains blocked and no requirement is omitted without justification.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
