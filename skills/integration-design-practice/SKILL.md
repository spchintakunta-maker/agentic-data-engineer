---
name: integration-design-practice
description: "Define upstream and downstream contracts. Use when assigned integration section."
---

# Integration section

## Procedure
1. Record producers and consumers.
2. Specify compatibility, error semantics and acknowledgements.
3. Define contract ownership and migration order.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A producer schema change identifies affected consumers and a compatible rollout.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
