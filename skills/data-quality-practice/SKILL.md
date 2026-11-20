---
name: data-quality-practice
description: "Verify grain, domain values and business rules. Use when assigned data quality report."
---

# Data quality report

## Procedure
1. Check uniqueness at the full key.
2. Test required fields and valid ranges.
3. Use null-safe assertions.
4. Document exceptions.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A duplicate composite key or invalid domain value is detected.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
