---
name: artifact-writer-practice
description: "Put the developer\u2019s next decision and the evidence for it at the top of the project record. Use when assigned project record."
---

# Project record

## Procedure
1. Open with a short review summary that states the outcome, why it matters, and what the developer should decide next. if no decision is needed, say what has been established.
2. Immediately list the evidence that could change that decision. cite the exact artifact id and version, or file path and recorded attempt. for each decisive check, state expected and observed results and what ran.
3. Surface blockers, failed checks, and unresolved questions before background. explain the consequence and name the next action or owner when known. label checks as executed, proposed, or blocked.
4. Move supporting context, reproduction steps, and decision history below the review summary. name the affected table, job, or file. use short sentences and familiar words. cut generic assurances, filler, and repeated claims.
5. Use attempt records to connect questions, supplied answers, decisions, output versions, and evaluator findings. quote human decisions exactly and identify what was approved.

## Required evidence
Record the input contract, inspected sources, expected behavior, observed behavior, and uncertainty. Separate executed checks from proposed checks.

## Acceptance
The opening states the outcome and next decision, puts any blocker before background, and points to exact evidence for each consequential claim.

## Failure handling
If evidence contradicts the contract, report the precise discrepancy. If evidence is absent, return blocked with a specific question or missing tool. Never rewrite the acceptance criteria to make the implementation pass.

## Handoff
Return the artifact and concise summary to the responsible lead. Use stable artifact versions and include the IDs of review comments addressed. Read `skills/evidence-and-handoffs/SKILL.md` for the shared completion contract.
