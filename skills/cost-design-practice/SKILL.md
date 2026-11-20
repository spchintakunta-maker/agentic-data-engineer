---
name: cost-design-practice
description: "Estimate resource costs and scaling constraints. Use when assigned cost and capacity section."
---

# Cost and capacity section

## Procedure
1. State volume and price assumptions.
2. Estimate scans, storage, backfills and concurrency.
3. Compare alternatives.
4. Mark unverified pricing.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Estimates show units and assumptions and do not invent current vendor prices.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
