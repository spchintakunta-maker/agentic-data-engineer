---
name: pii-design-practice
description: "Design handling of sensitive fields and identity data. Use when assigned pii section."
---

# PII section

## Procedure
1. Inventory sensitive fields without copying real values.
2. Define masking and tokenization.
3. Trace deletion and retention through derived outputs.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Derived tables and test fixtures are included in deletion and exposure analysis.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
