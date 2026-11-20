---
name: config-review-practice
description: "Review configuration semantics and references. Use when assigned configuration findings."
---

# Configuration findings

## Procedure
1. Compare schema and existing patterns.
2. Inspect defaults and compatibility.
3. Identify accidental scope expansion.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A syntactically valid but semantically wrong reference is identified.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
