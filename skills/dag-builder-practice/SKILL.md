---
name: dag-builder-practice
description: "Implement orchestration from accepted task contracts. Use when assigned dag implementation artifact."
---

# DAG implementation artifact

## Procedure
1. Map task dependencies and data readiness.
2. Use framework conventions.
3. Parameterize backfills.
4. Ensure parse-time code has no external side effects.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
DAG structure and scheduling agree with the design and credentials are never embedded.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
