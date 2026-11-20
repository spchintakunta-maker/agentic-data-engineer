---
name: documentation-writer-practice
description: "Write concise technical documentation and human review packets. Use when assigned review packet and documentation."
---

# Review packet and documentation

## Procedure
1. Lead with outcome and changes.
2. Link diffs and evidence.
3. List unresolved decisions.
4. Avoid unsupported completion claims.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A reviewer can identify the decision, consequence and evidence without reading every agent log.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
