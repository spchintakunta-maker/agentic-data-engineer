---
name: python-design-practice
description: "Design Python task logic and interfaces. Use when assigned python task design section."
---

# Python task design section

## Procedure
1. Define input/output types and failure behavior.
2. Specify bounded memory and pagination.
3. Design deterministic transforms and retry-safe side effects.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Retries cannot duplicate external effects and malformed input has a defined disposition.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
