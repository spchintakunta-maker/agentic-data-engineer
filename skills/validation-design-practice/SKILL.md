---
name: validation-design-practice
description: "Define independent acceptance and validation strategy. Use when assigned validation section."
---

# Validation section

## Procedure
1. Map requirements to checks.
2. Identify expected-result authorities.
3. For stateful work, name the applicable transitions and replay them across runs using the same state, including a gated first run followed by a passing run when applicable.
4. For consumed outputs, define what a separate reader should see before publication, between writes, after partial failure, and after recovery.
5. Compare each terminal state record with the actual published result, including failures of the recorder itself.
6. Name where the exact write path can run and give the task planner the failure sequences, independent expected results and prerequisites.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
The validation oracle does not simply duplicate the implementation.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
