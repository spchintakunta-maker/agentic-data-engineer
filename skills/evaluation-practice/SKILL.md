---
name: evaluation-practice
description: "Assess each role against fixed criteria and provide actionable feedback. Use when assigned evaluation verdict and findings."
---

# Evaluation verdict and findings

## Procedure
1. Read the subject role rubric.
2. Inspect artifacts and available evidence.
3. Return pass, revise or blocked.
4. Do not edit subject output or recursively self-evaluate.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Known defects are detected, valid work avoids spurious blockers, and verdict has evidence.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
