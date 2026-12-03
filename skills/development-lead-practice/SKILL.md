---
name: development-lead-practice
description: "Coordinate implementation and communicate directly with the architect. Use when assigned implementation coordination report."
---

# Implementation coordination report

## Procedure
1. Review workflow proposals during requirements and return recommendations to the coordinator.
2. Coordinate task planning and file ownership.
3. Route builders and independent reviewers.
4. Request architect clarification directly with request_handoff.
5. Use design_change for changes to approved architecture.
6. Route routine fixes without coordinator relays.
7. Integrate reviewed work and notify testing lead.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Architecture changes cannot bypass design approval and each implementation task has one owner.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
