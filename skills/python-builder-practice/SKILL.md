---
name: python-builder-practice
description: "Implement bounded Python transformations. Use when assigned python implementation artifact."
---

# Python implementation artifact

## Procedure
1. Use typed boundaries.
2. Implement deterministic transformations.
3. Handle malformed data and retry semantics.
4. Avoid hidden network or filesystem effects.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Edge cases and resource bounds are explicit and unsupported dependencies are not invented.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
