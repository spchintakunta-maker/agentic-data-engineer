# Evaluation and improvement

## Three distinct layers

1. **Deterministic verification:** schema validation, fixture queries, reconciliation, state invariants, access denials and mutation checks. These establish specific executable facts.
2. **Per-deliverable role evaluation:** a separate evaluation agent inspects the subject's task, fixed criterion, completion and tool evidence. It returns pass, revise or blocked with findings.
3. **System improvement:** retrospective identifies recurring defects, review burden and failed assumptions, then proposes scoped changes tested against regression and holdout cases.

The architect, coordinator, writers, builders, reviewers and retro can request an independent evaluation when submitting their work. The evaluator is assessed separately against benchmark cases to avoid an infinite evaluation chain. One model judging another is not independent proof of correctness.

## Rubric

Score these dimensions separately when designing richer reports: correctness, completeness, cross-contract consistency, evidence quality, clarity and scope discipline. Critical correctness or permission failures block acceptance regardless of prose quality. Role-specific critical criteria are in each agent definition and registry.

A revision must respond to specific findings. Criteria remain stable during the loop. After three subject attempts, the workflow blocks and requires a human retry decision with a reason. No hidden unlimited repair loop exists.

## Review end-to-end coverage

Within a project, open **Evaluations → End-to-end coverage**. Each row links an outcome or risk to its planned tests. Open a test to see its starting state, required environment, published file versions, and expected and actual values. A passing result requires every expected value to match the corresponding observation. A changed test plan or published input requires current evidence.

The project coverage view answers whether the planned data workflow behaved as expected. Deliverable reviews and benchmark cases measure how agents handled their assigned work. [Follow coverage through the project stages](ORCHESTRATION.md#follow-outcomes-and-risks-from-requirements-to-release).

Run the synthetic orders approval journey locally:

```bash
python3 -m unittest tests.test_acceptance_e2e -v
```

The test uses scripted ADE assignments and SQLite to exercise planning, replay, rollback, a failed test, a builder revision, stale evidence, and release approval.

## Included benchmark

Open **ADE Evaluations** in the dashboard sidebar to browse the 11 synthetic cases, including three holdouts. Open a case to read its candidate response, supplied evidence, and expected verdict. The two artifact-writing cases check whether the opening gives the reviewer the decision, evidence, and blockers. The page validates and displays the dataset without running a model.

Within a project, open **Evaluations** to see deliverable verdicts, agent validation reports, and recorded executable checks. The status of each tool result applies to the scope shown. You can open the relevant attempt or report from the same page.

```bash
python3 scripts/evaluate.py
```

This checks the dataset structure without invoking a model.

With a configured provider, an explicitly requested live run uses:

```bash
python3 scripts/evaluate.py --live --split regression
python3 scripts/evaluate.py --live --split holdout
```

The live runner omits expected labels from model requests. It prints the dataset hash, agent-definition hashes, provider model, findings and accuracy to the terminal. These calls may incur provider charges. The local source-discovery tool excludes `evals/`. A fully privileged external harness must also isolate labels.

Use blinded candidate/version identifiers when comparing prompt changes. Add realistic raw task inputs, independent ground truth, nuisance variation and known-negative cases for each role before relying on measured aggregate scores. Track false positives as well as defects missed. Promote neither broad lessons nor new policies solely because one benchmark improved.

## Independent forward test performed

A separate agent received only the incremental-validation skill, contract and candidate SQL. It executed fixture checks and independently identified stale-version overwrites, equal-version mutation and tombstone resurrection. It also found mutable expected-evidence snapshots in the fixture implementation. The snapshots were corrected, and equal-version and stale-tombstone scenarios were added. This validates one skill example, not the whole catalog's intelligence.

## Measuring useful throughput

Collect elapsed delivery time, human review time, interventions, revisions, blocked checks, escaped defects, model usage and accepted requirements. The runtime records events and usage where supplied, but does not yet provide a normalized productivity dashboard or dollar-cost accounting. Establish a human-only baseline and compare matched work before claiming a multiplier.

## Review a single attempt

Open **Evidence** in the project and select a run. You can also call the human CLI with `{"action":"attempt","project_id":"…","attempt_id":"…"}`. Each claim receives a new ID, even after a retry resets the attempt budget. Project exports retain these records.

**Asked** shows questions from that attempt and any later human answer. **Received** shows answers supplied in the attempt packet. A supplied answer alone does not establish that the agent used it. A decision can cite the answer or an exact artifact version and explain the choice. That explanation comes from the agent. Tool events and the evaluator verdict are recorded independently.

During approval, optionally select the recommendations you endorse and explain why in your own words. Leaving the selection empty records stage approval only. Earlier project records remain available in Activity. Missing attempt links in those records are unknown.
