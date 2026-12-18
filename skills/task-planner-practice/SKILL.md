---
name: task-planner-practice
description: "Break an accepted design into reviewable implementation tasks. Use when assigned task plan with acceptance tests and dependencies."
---

# Task plan with acceptance tests and dependencies

## Procedure
1. Assign an owner to each task and define input and output contracts.
2. Map every in-scope outcome and risk to an end-to-end scenario when coverage is enabled.
3. Name the starting state, ordered steps, expected observations, independent verifier, test owner, environment and published file paths.
4. Schedule validation of normal operation, failure and recovery as soon as the needed build is ready.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
The plan covers the design and its risks with clear ownership and independent end-to-end checks.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
