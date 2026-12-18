---
name: recovery-validation-practice
description: "Verify reruns, partial failures and backfill recovery. Use when assigned recovery report."
---

# Recovery report

## Procedure
1. Inject bounded fixture failures.
2. Check through a separate reader connection that partial writes do not violate the agreed publication behavior.
3. Compare recorded state with the actual output after success, a failed rebuild, a failed state update, and recovery.
4. Rerun the same input after failure.
5. Test range backfills and restart checkpoints.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
A failure halfway through a load leaves no partially committed target.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
