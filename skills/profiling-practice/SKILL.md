---
name: profiling-practice
description: "Measure bounded synthetic or approved data samples. Use when assigned profiling report."
---

# Profiling report

## Procedure
1. Describe sample scope and limitations.
2. Measure nulls, cardinality and distributions.
3. Identify anomalies without assuming they are defects.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Sample findings are not asserted as guarantees about the whole dataset.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
