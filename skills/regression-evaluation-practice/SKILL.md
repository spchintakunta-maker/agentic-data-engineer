---
name: regression-evaluation-practice
description: "Test proposed agent and skill changes before promotion. Use when assigned before-and-after evaluation report."
---

# Before-and-after evaluation report

## Procedure
1. Use versioned cases and held-out tasks.
2. Compare defect detection, false positives and effort.
3. Mark trade-offs.
4. Recommend promotion or rejection.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Improvement on one example does not hide regression on unrelated tasks.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
