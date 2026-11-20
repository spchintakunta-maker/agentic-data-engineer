---
name: unit-testing-practice
description: "Verify isolated SQL and Python task behavior. Use when assigned unit test report."
---

# Unit test report

## Procedure
1. Use small fixtures with independent expected results.
2. Exercise malformed and boundary inputs.
3. Assert behavior rather than implementation details.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
An intentionally broken transformation makes a meaningful assertion fail.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
