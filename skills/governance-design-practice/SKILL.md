---
name: governance-design-practice
description: "Define ownership, access, retention and audit requirements. Use when assigned governance section."
---

# Governance section

## Procedure
1. Classify assets.
2. Map least-privilege access.
3. Define owners and audit trails.
4. Specify retention and deletion propagation.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Every sensitive asset has an owner and a concrete enforcement point.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
