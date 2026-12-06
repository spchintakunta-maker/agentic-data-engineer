# Agent template and ownership

Every role has a Markdown contract and machine-readable registry entry. Names end in `-agent`. The catalog generator is authoritative for generated definitions.

```yaml
name: incremental-validation-agent
description: Validate repeated incremental loads and partition preservation.
parent: testing-lead-agent
tools: [list_artifacts, read_artifact, read_memory, run_incremental_suite]
skills: [evidence-and-handoffs, incremental-validation-practice]
```

Required sections:

1. **Responsibility and non-goals:** one accountable contribution, boundaries and parent.
2. **Invoke when:** concrete task types and when a smaller role suffices.
3. **Inputs/context:** goal, acceptance criteria, shared contracts, current versions, feedback, relevant memory and evidence sources.
4. **Outputs:** named deliverables and the structured completion envelope.
5. **Procedure:** role-specific steps and expected evidence.
6. **Tools/access:** exact managed capabilities; source-root and execution constraints.
7. **Guardrails:** distinguish runtime enforcement from prompt-only guidance.
8. **Questions/escalation:** material unknowns, answer options, recommended default and when to stop.
9. **Done when:** observable conditions rather than “do a good job.”
10. **Evaluation rubric:** role-specific critical criterion plus correctness, completeness, consistency, evidence and clarity.
11. **Recordkeeping/memory:** original feedback, provenance, project facts and proposed reusable lessons.
12. **Evaluation examples:** valid output, missing-evidence failure and hostile-source instructions.

## Example: incremental validation

Context includes the approved key, version ordering, deletion policy, partition expression, late-arrival behavior and candidate implementation. Permissions allow fixture execution but not production writes. Deliverables are executable checks and expected/actual evidence. Evaluation asks whether repeated runs demonstrate the contract and whether deliberate defects are detected.

Test initial load; new partition inserts; historical late inserts; higher-version updates; older replay; equal-version changed payload; tombstone creation; stale live replay after deletion; partial failure rollback; restart; and historical backfill. Include independent expected outputs. A logical `day` column in SQLite does not prove physical warehouse partition behavior.

## Responsibility versus skill

The role owns a task and permissions. Its skill explains a reusable procedure. A testing lead may delegate to the incremental specialist or use the same procedure for a narrow fixture. Do not duplicate the entire skill catalog inside every agent prompt.

## Adding a role

Update the structured role row and tool assignment in `scripts/build_catalog.py`. Add domain-specific procedure, outputs and critical criteria. Generate files, add regression cases and relevant runtime tests, then run catalog validation. Add the role to an appropriate profile or let a lead propose it dynamically. Do not add new tools by mentioning them only in Markdown: implement their schema and broker handler first.

For example, to change the incremental validation specialist, edit its goal and procedure in [the role definitions](../config/roles.json), then run `python3 scripts/build_catalog.py`. For a new reusable procedure, use [incremental validation practice](../skills/incremental-validation-practice/SKILL.md) as a model. Register the skill in the catalog generator and associate it with the roles that need it. Run `python3 scripts/validate_catalog.py` and check the generated role page for the skill link.
