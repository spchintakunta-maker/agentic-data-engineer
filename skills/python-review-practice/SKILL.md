---
name: python-review-practice
description: "Independently review Python correctness and safety. Use when assigned python findings."
---

# Python findings

## Procedure
1. Inspect error handling, bounded resources, retry behavior and dependency assumptions.
2. Cite locations and test gaps.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Feedback is actionable and not a generic rewrite request.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
