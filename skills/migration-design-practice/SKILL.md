---
name: migration-design-practice
description: "Design schema migrations, historical corrections and rollback. Use when assigned migration section."
---

# Migration section

## Procedure
1. Compare old and new contracts.
2. Define backfill range and checkpointing.
3. Preserve consumer compatibility.
4. Specify rollback triggers and limits.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Rollback feasibility is explicit for irreversible or destructive changes.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
