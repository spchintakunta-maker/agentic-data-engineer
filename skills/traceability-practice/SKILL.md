---
name: traceability-practice
description: "Map requirements to implementation and evidence. Use when assigned coverage matrix."
---

# Coverage matrix

## Procedure
1. Assign stable requirement ids.
2. Link artifact versions and checks.
3. Flag missing or stale evidence.
4. Preserve exclusions.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A requirement without evidence is visibly incomplete.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
