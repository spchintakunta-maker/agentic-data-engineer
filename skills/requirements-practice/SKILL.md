---
name: requirements-practice
description: "Establish measurable scope and business acceptance criteria. Use when assigned requirements and assumptions register."
---

# Requirements and assumptions register

## Procedure
1. Identify the consumer, business goal and measurable expected outcomes.
2. Give each outcome an out id and each plausible failure a risk id when coverage is enabled.
3. Describe the correct behavior if a failure occurs and preserve ids through revisions.
4. Separate confirmed facts from assumptions and ask the human to decide any scope exclusions.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Every outcome and risk has an observable expected result, and scope decisions are explicit.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
