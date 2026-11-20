---
name: privacy-validation-practice
description: "Validate privacy controls and access boundaries. Use when assigned privacy evidence report."
---

# Privacy evidence report

## Procedure
1. Test path and tool denials.
2. Inspect synthetic artifacts for sensitive exposure.
3. Map untestable iam controls to pending checks.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A denied tool or path cannot be accessed through an alternative managed-tool route.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
