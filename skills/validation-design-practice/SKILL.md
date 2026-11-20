---
name: validation-design-practice
description: "Define independent acceptance and validation strategy. Use when assigned validation section."
---

# Validation section

## Procedure
1. Map requirements to checks.
2. Identify expected-result authorities.
3. Include negative and sequential-run scenarios.
4. Define allowed environments.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
The validation oracle does not simply duplicate the implementation.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
