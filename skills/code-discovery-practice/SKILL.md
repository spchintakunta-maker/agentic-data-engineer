---
name: code-discovery-practice
description: "Find implementation patterns and relevant repository evidence. Use when assigned repository evidence map."
---

# Repository evidence map

## Procedure
1. List bounded files.
2. Inspect relevant examples and tests.
3. Cite paths.
4. Distinguish actual conventions from guesses.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Recommendations are supported by inspected code and no secret or out-of-root path is read.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
