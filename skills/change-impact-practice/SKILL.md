---
name: change-impact-practice
description: "Identify effects of proposed changes and review feedback. Use when assigned impact map."
---

# Impact map

## Procedure
1. Assess new additions as well as modifications before design approval.
2. Trace producers and consumers.
3. Enumerate affected schemas, code and integration points.
4. Identify tests and documentation to refresh.
5. Flag approval invalidation.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A changed grain reaches model, SQL, join tests and downstream consumers.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
