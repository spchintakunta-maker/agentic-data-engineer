---
name: testing-lead-practice
description: "Coordinate specialist checks and aggregate evidence. Use when assigned coverage and validation summary."
---

# Coverage and validation summary

## Procedure
1. Route routine repair findings directly to development-lead using request_handoff.
2. Escalate contract changes through development-lead for an architect design_change and renewed approval.
3. Select applicable specialists.
4. Map requirements to checks.
5. Record passed, failed, blocked and not-applicable outcomes.
6. Mark required writes as unverified when they cannot execute, and request a revision-pinned report from authorized ci or an isolated target environment.
7. When the repository has an automated reviewer, ask for its findings on the same revision before validation approval.
8. Triage review findings into a confirmed defect, a design decision, or a feature gap. record the rationale and ask the requester if the distinction would change scope.
9. Never infer execution from code inspection.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
Missing execution remains blocked and no requirement is omitted without justification.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
