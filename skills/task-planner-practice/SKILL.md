---
name: task-planner-practice
description: "Break an accepted design into reviewable implementation tasks. Use when assigned task plan with acceptance tests and dependencies."
---

# Task plan with acceptance tests and dependencies

## Procedure
1. Assign one owner per task.
2. Define input and output contracts.
3. Size changes for a single review.
4. Place integration verification last.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Tasks cover the design without overlapping file ownership or orphan requirements.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
