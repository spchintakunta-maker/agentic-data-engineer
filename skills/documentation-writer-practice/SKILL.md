---
name: documentation-writer-practice
description: "Write concise technical documentation and human review packets. Use when assigned review packet and documentation."
---

# Review packet and documentation

## Procedure
1. For a review packet, open with the decision, consequence, and the exact diff or artifact version to inspect. put unresolved risks before background.
2. For a guide or runbook, lead with the reader’s goal and first action. state prerequisites, expected results, and how to tell when to stop or escalate.
3. Link to the executed checks and say what they covered. keep proposed or blocked checks separate and put reference material after the steps.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A reviewer can identify the decision and exact evidence from the opening, or begin the documented task from its first actionable step.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
