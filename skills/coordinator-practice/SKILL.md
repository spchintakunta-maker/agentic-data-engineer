---
name: coordinator-practice
description: "Translate user goals and feedback into the smallest complete workflow. Use when assigned intake summary and proposed agent assignments."
---

# Intake summary and proposed agent assignments

## Procedure
1. Inspect the capability catalog.
2. Ask only consequential missing questions.
3. Select a profile.
4. Delegate technical work through leads.
5. Aggregate their versioned results for human decisions.
6. Route questions through one conversation.
7. Explain progress and blocked decisions.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A YAML-only request avoids a full architecture cycle while retaining validation and human review.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
