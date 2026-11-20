---
name: schema-validation-practice
description: "Verify schema and compatibility contracts. Use when assigned schema check report."
---

# Schema check report

## Procedure
1. Compare actual metadata against expected contracts.
2. Check required fields, types and evolution.
3. Exercise negative fixtures.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
An incompatible type or missing required column fails a check.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
