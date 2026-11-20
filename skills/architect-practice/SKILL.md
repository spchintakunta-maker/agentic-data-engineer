---
name: architect-practice
description: "Lead the integrated technical design across all sections. Use when assigned architecture spine and consistency review."
---

# Architecture spine and consistency review

## Procedure
1. Define shared assumptions and interfaces.
2. Delegate sections.
3. Reconcile contradictions.
4. Review impacts of revisions.
5. Surface trade-offs and unresolved decisions.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
All section contracts agree on grain, keys, time semantics, failure handling and ownership.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
