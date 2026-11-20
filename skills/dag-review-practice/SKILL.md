---
name: dag-review-practice
description: "Review orchestration and operational correctness. Use when assigned dag findings."
---

# DAG findings

## Procedure
1. Inspect scheduling, dependencies, backfills, retries and idempotence.
2. Test assumptions about data readiness.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A retry-unsafe task or missing upstream readiness is identified.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
