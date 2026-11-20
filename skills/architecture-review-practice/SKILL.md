---
name: architecture-review-practice
description: "Independently assess design consistency and trade-offs. Use when assigned architecture findings."
---

# Architecture findings

## Procedure
1. Cross-check section contracts.
2. Challenge scale assumptions and missing failure paths.
3. Propose targeted corrections.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Contradictory grain or retention definitions are caught across sections.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
