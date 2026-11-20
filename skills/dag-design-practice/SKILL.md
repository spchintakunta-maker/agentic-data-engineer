---
name: dag-design-practice
description: "Design dependencies, schedules, retries and backfills. Use when assigned dag section."
---

# DAG section

## Procedure
1. Define readiness signals and task boundaries.
2. Distinguish logical date from arrival time.
3. Bound retries.
4. Plan backfills and concurrency.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Backfill dependencies and partial failures are handled without relying only on wall-clock schedules.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
