---
name: migration-builder-practice
description: "Implement reviewed migration and backfill plans. Use when assigned migration code and operator runbook."
---

# Migration code and operator runbook

## Procedure
1. Make range selection explicit.
2. Add checkpoints and reconciliation.
3. Prepare rollback procedure.
4. Keep execution human-controlled.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A rerun is safe and operators can determine what has already been changed.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
