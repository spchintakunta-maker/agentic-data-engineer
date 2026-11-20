---
name: environment-discovery-practice
description: "Identify dialects, frameworks and execution constraints. Use when assigned environment compatibility report."
---

# Environment compatibility report

## Procedure
1. Read declared dependency and configuration files.
2. Record versions and targets.
3. Identify available test environments.
4. Label unverified runtime assumptions.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A declared version is not confused with a verified installed or deployed version.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
