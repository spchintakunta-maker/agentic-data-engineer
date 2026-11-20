---
name: data-model-design-practice
description: "Design entities, grains, keys and schema evolution. Use when assigned data model section."
---

# Data model section

## Procedure
1. Specify entity grain and keys.
2. Model history and deletes.
3. Define dimensions and facts.
4. Evaluate schema evolution and consumer compatibility.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Every table has an explicit grain and legitimate many-to-many relationships are not hidden.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
