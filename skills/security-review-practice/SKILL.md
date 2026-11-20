---
name: security-review-practice
description: "Review permission and data-exposure risks. Use when assigned security findings."
---

# Security findings

## Procedure
1. Trace trust boundaries and tool capabilities.
2. Inspect secret handling and input validation.
3. Distinguish enforced restrictions from prompt instructions.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A prompt-only prohibition is never represented as a sandbox boundary.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
