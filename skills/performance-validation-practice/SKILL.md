---
name: performance-validation-practice
description: "Validate cost and performance assumptions. Use when assigned performance evidence report."
---

# Performance evidence report

## Procedure
1. Record fixture size and elapsed measurements.
2. Compare complexity and scan estimates.
3. Flag need for representative benchmarks.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Tiny fixtures never establish production throughput or vendor cost claims.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
