---
name: integration-builder-practice
description: "Implement adapters and contract boundaries. Use when assigned integration implementation artifact."
---

# Integration implementation artifact

## Procedure
1. Preserve provider-neutral interfaces.
2. Implement bounded retries and pagination.
3. Normalize errors.
4. Test compatibility.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Timeouts and malformed responses are handled without silently reporting success.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
