---
name: integration-testing-practice
description: "Verify task and adapter boundaries. Use when assigned integration test report."
---

# Integration test report

## Procedure
1. Exercise producer/consumer contracts.
2. Check failures and timeout behavior.
3. Validate configuration references and dag dependency contracts.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Components that pass alone but disagree on schema or semantics fail integration.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
