"""Run bounded, deterministic demo workers through ADE's normal service interface."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

DEMO = Path(__file__).resolve().parent
GOAL = 'Orders replay tutorial: retry a batch without changing revenue'


CORRECTION_GOAL = 'Preserve corrected order amounts when an older source version arrives later.'
CORRECTIONS = DEMO / 'tutorial/corrections'
CORRECTION_REASON = 'The stale delivery restored $40 over the corrected $45. Use the newest source version.'
CORRECTED = {"rows": [[1010, 80], [1042, 45]], "revenue": 125}

BUILD_GOAL = 'Build an orders table from the two source deliveries and report total revenue.'
MODEL_PATH = 'models/fct_orders.sql'
BATCH_QUESTION = 'Should the orders report include the source delivery batch?'
REVENUE_ONLY = 'Order ID and amount only'
WITH_BATCH = 'Include the source batch'
FIRST_MODEL = """{{ config(materialized='incremental', incremental_strategy='append', unique_key='order_id') }}

select order_id, amount
from {{ ref('orders') }}
where batch = {{ var('batch') | int }}
"""
EXPECTED = {"rows": [[1010, 80], [1042, 40]], "revenue": 120}


def assign(key, agent, stage, task, **options):
    return dict(key=key, agent=agent+'-agent', stage=stage, task=task, acceptance=task, **options)


def measure(sql, first_load, corrections=False):
    """Execute the published SQL. The model itself selects the incremental strategy."""
    python = Path(os.environ['DEMO_DBT_PYTHON']).absolute()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for filename in ('dbt_project.yml', 'profiles.yml', 'replay.py'):
            shutil.copy(DEMO/filename, root)
        shutil.copytree(DEMO/'seeds', root/'seeds')
        (root/'models').mkdir()
        (root/'models/fct_orders.sql').write_text(sql)
        command = ('import json, replay; print(json.dumps(replay.run("append", retry='
                   + repr(not first_load) + ')))')
        if corrections:
            shutil.copy(CORRECTIONS / 'orders.csv', root / 'deliveries.csv')
            shutil.copy(CORRECTIONS / 'check.py', root)
            command = 'import json, check; print(json.dumps(check.run()))'
        proc = subprocess.run([str(python), '-c', command], cwd=root, capture_output=True, text=True,
                              env=dict(os.environ, PATH=str(python.parent) + os.pathsep + os.environ['PATH']))
        if proc.returncode:
            raise RuntimeError('dbt failed before producing evidence.\n' + (proc.stdout + proc.stderr)[-3000:])
        return json.loads(proc.stdout.splitlines()[-1])


def model_passed(report, corrections=False):
    if corrections:
        return report == dict(first_delivery={"rows": [[1010, 80]], "revenue": 80},
                              baseline=EXPECTED, correction=CORRECTED,
                              repeat_correction=CORRECTED, stale_delivery=CORRECTED)
    return bool(report) and all(snapshot == EXPECTED for snapshot in report.values())


def run_job(packet, tool):
    ctx = packet["context"]
    role = packet["agent"].removesuffix("-agent")
    goal = ctx["goal"]
    stage = ctx["project_stage"]
    task = ctx["task"]
    fields = {}
    summary = None

    def read(ref):
        return tool("read_artifact", artifact_id=ref["artifact_id"], version=ref["version"])["body"]

    def existing_model():
        for asset in ctx["artifacts"]:
            if asset["title"] == MODEL_PATH + " (unapproved inherited reference)":
                return read(dict(artifact_id=asset["id"], version=asset["version"]))
        raise ValueError("Derive this project from the preceding released pipeline, including its artifacts.")

    first_load = goal == BUILD_GOAL
    corrections = goal == CORRECTION_GOAL
    batch_choice = next(
        (q["answer"] for q in ctx["questions"] if q["text"] == BATCH_QUESTION and q["answer"]),
        None,
    )
    include_batch = batch_choice == WITH_BATCH
    if goal == "Trace the orders reporting table to its source using the dbt inventory.":
        if role in ("coordinator", "discovery-lead"):
            target = "discovery-lead" if role == "coordinator" else "metadata-discovery"
            body = ("Trace the orders model using the approved inventory." if role == "coordinator"
                    else "Read the metadata export and report the upstream asset.")
            fields["assignments"] = [assign("trace", target, "discover", body)]
        elif role == "metadata-discovery":
            assets = tool("read_metadata")
            body = json.dumps(assets, indent=2)
            fields["evidence"] = [{"tool": "read_metadata", "assets": assets}]
        else:
            raise ValueError("The scripted investigation ends at discovery.")
        return dict(status="complete", summary=task, artifact=body, questions=[], feedback_responses=[],
                    **({"evidence": []} | fields))
    if goal not in (BUILD_GOAL, GOAL, CORRECTION_GOAL):
        raise ValueError("The local orders worker supports the workshop goals. Configure a model for other projects.")

    if role=='coordinator' and stage=='requirements':
        body='Keep one row per order_id. Replaying batch 2 must preserve both rows and $120 revenue.'
        if first_load:
            if batch_choice is None:
                return dict(
                    status="blocked",
                    summary="Waiting for the report column requirement.",
                    artifact="The orders report needs one row per order. Confirm whether readers also need the source batch.",
                    questions=[dict(text=BATCH_QUESTION, options=[REVENUE_ONLY, WITH_BATCH],
                                    recommended=REVENUE_ONLY)],
                    evidence=[],
                    feedback_responses=[],
                )
            body = (
                "Load both source deliveries once. Return one row per order and $120 total. "
                + ("Include batch for delivery-level tracing." if include_batch else
                   "Publish only order_id and amount.")
            )
        if corrections:
            body = 'After order 1042 changes to $45, a replay or stale delivery must keep two rows and $125.'
        fields['assignments']=[
            assign('discover','discovery-lead','discover','Inspect the orders source.'),
            assign('design','architect','design','Plan the orders contract.'),
            assign('plan','development-lead','task-plan','Plan the implementation and review.')]
    elif role=='discovery-lead':
        body='Trace the batch filter and identify the retry strategy.'
        if first_load:
            body = 'Inspect the dbt project settings for the new orders model.'
        fields['assignments']=[assign('source','code-discovery','discover',body)]
    elif role=='code-discovery':
        if first_load:
            body = tool('read_source', path='dbt_project.yml')['text']
        else:
            body = 'Existing reporting model:\n\n' + existing_model()
    elif role=='architect' and not ctx.get('dependency_results'):
        body='Assess the consumer impact before approving the order grain.'
        fields['assignments']=[assign('impact','change-impact','design',body),
            assign('contract','architect','design','Finalize the orders contract.',depends_on=['impact'])]
    elif role=='change-impact':
        body='A duplicate order changes both row counts and total revenue. Check both after replay.'
        if first_load:
            body = 'Revenue consumers need two distinct orders totaling $120 after the first two deliveries.'
        if corrections:
            body = 'Counting two distinct orders can still hide a stale amount in the revenue report.'
    elif role=='architect':
        body='Use one row per order_id. Replace an existing order on retry and compare both snapshots.'
        if first_load:
            columns = 'order_id, amount, and batch' if include_batch else 'order_id and amount'
            body = f'Load each batch once. Publish {columns} at one row per source order.'
        if corrections:
            body = 'Use source_version per order as the authority. Keep received history and publish the newest amount for each affected ID.'
    elif role=='development-lead' and stage=='task-plan':
        body='Assign a builder and an independent reviewer.'
        fields['assignments']=[assign('plan','task-planner','task-plan',body)]
    elif role=='task-planner':
        body='Build the orders model, then review its exact version.'
        review = assign('review', 'sql-review', 'build', 'Review the first two deliveries.',
                        depends_on=['build'])
        if not first_load:
            review.update(task='Review orders replay.', template_id='review_sql_replay')
        if corrections:
            body = ('Builder: publish the inherited SQL for testing. Testing lead: run versions 1, 2, '
                    'then 1 for order 1042. Reviewer: check the exact SQL version and compare every snapshot.')
            review['task'] = 'Review correction and stale-delivery evidence for the assigned SQL version.'
        fields['assignments']=[assign('build','sql-builder','build','Maintain one row per order.'),
            review]
    elif role=='sql-builder':
        fixed=bool(ctx['assignment'].get('revision_request'))
        sql = FIRST_MODEL if first_load else existing_model()
        if first_load and include_batch:
            sql = sql.replace("select order_id, amount", "select order_id, amount, batch")
        if fixed and corrections:
            sql = (CORRECTIONS / 'fct_orders.sql').read_text()
        elif fixed:
            if "'append'" not in sql:
                raise ValueError('The tutorial revision expects an append model.')
            sql = sql.replace("'append'", "'delete+insert'")
        body=json.dumps(tool('write_workspace',path='models/fct_orders.sql',text=sql))
    elif role=='testing-lead' and ctx.get('validation_inputs'):
        ref=next(iter(ctx['validation_inputs'].values()))['files'][0]
        data=measure(read(ref), first_load, corrections)
        failed=not model_passed(data, corrections)
        evidence=dict(sql=ref,report=data)
        fields.update(validation_outcome='needs_fix' if failed else 'passed',evidence=[evidence])
        body=json.dumps(evidence,indent=2)
        checkpoint, observed = list(data.items())[-1]
        summary = (f"SQL v{ref['version']} · {checkpoint.replace('_', ' ').capitalize()}: "
                   f"{len(observed['rows'])} rows, ${observed['revenue']} revenue.")
        if failed:
            tool('request_handoff',target='development-lead-agent',kind='consultation',
                 task=CORRECTION_REASON if corrections else 'Replay duplicated order 1042. Route the correction through build review.',
                 artifact_ids=[ref['artifact_id']])
    elif role in ('development-lead','testing-lead') and ctx.get('handoff'):
        body='The assigned SQL review will request the keyed revision. Verify the revised version before approval.'
    elif role=='sql-review':
        dep,=ctx['dependency_results']
        ref=json.loads(read(dep))
        data=measure(read(ref), first_load, corrections)
        body=json.dumps(dict(sql=ref,report=data),indent=2)
        if not model_passed(data, corrections):
            fields['request_changes']=dict(job_id=dep['job_id'],version=dep['version'],
                                           reason=CORRECTION_REASON if corrections else 'Replay duplicated order 1042. Replace rows by order_id.')
    elif role=='coordinator' and stage=='validate':
        body='Review the testing lead’s versioned load evidence before release.'
    elif role=='coordinator' and stage=='release':
        body='Prepare the pipeline guide and on-call runbook for review.'
        fields['assignments']=[assign('guide','documentation-writer','release','Publish the pipeline guide.'),
            assign('runbook','documentation-writer','release','Publish the on-call runbook.')]
    elif role=='documentation-writer' and 'technical_spec' in ctx:
        columns = 'order_id, amount, and batch' if include_batch else 'order_id and amount'
        design = ('Replace orders by order ID when a delivery repeats.' if not first_load else
                  'Read each of the first two deliveries in order.')
        if corrections:
            design = 'Keep the amount from the highest source_version for each order.'
        expected = ('After the $45 correction, replay and stale delivery keep both orders and $125.'
                    if corrections else 'The two published rows are (1010, 80) and (1042, 40), totaling $120.')
        steps = ('Load versions 1, 2, and then the stale version 1 for order 1042.'
                 if corrections else 'Load deliveries 1 and 2.' if first_load else
                 'Load deliveries 1 and 2, then replay delivery 2 in the same database.')
        source_list = ctx['technical_spec']['sources']
        architecture = next(ref for ref in reversed(source_list)
                            if ref['owner'] == 'architect-agent')
        body = f"""# Orders model technical specification

## Review summary
Approve the reporting model for the workshop. {design}

## Requirements and scope
The report provides one row per order so readers can sum revenue. {expected}
Deployment to a shared warehouse is outside this workshop.

## Architecture and change impact
The dbt model reads the order seed and publishes the reporting table used by the revenue query.
A duplicate or outdated row changes that query's total. See {architecture['artifact_id']} v{architecture['version']}.

## Interfaces and data contracts
The model publishes {columns} at order grain. The input delivery is selected by batch.
The amount comes from the order source and is measured in whole dollars.

## Data and control flow
{steps} Compare the committed reporting rows after each load.

## Decisions and tradeoffs
Order ID defines the reporting key. Checking both rows and revenue can catch incorrect amounts that a distinct-count check would miss.

## Operations, risks, and open items
The workshop runs in an isolated local database. If a load fails or a snapshot differs, keep release approval open and inspect the SQL version and run report.

## Validation plan
Planned. {steps} Compare the resulting order IDs, amounts, and total against the source records. {expected}
"""
    elif role=='documentation-writer':
        name='RUNBOOK.md' if 'runbook' in task else 'README.md'
        for asset in reversed(ctx["artifacts"]):
            if asset["owner"] == "testing-lead-agent" and asset["title"] == "Coverage and validation summary":
                ref = dict(artifact_id=asset["id"], version=asset["version"])
                try:
                    report = json.loads(read(ref))["report"]
                except (ValueError, KeyError):
                    continue
                if model_passed(report, corrections):
                    break
        else:
            raise ValueError("No passing validation report was found.")
        body=(DEMO/name).read_text()+'\n\n## Evidence from this run\n\n'+read(ref)
        if first_load:
            guide = ('Load deliveries 1 and 2 once, then sum amount in fct_orders.'
                     if name == 'README.md' else
                     'Compare both order IDs and their amounts against the seed before accepting the load.')
            body = guide + '\n\nFirst-load evidence:\n' + read(ref)
        if corrections:
            note = ('For each affected order, select the highest source_version across received deliveries.'
                    if name == 'README.md' else
                    'If revenue returns to $120, compare source_version for order 1042 in batches 3 and 4.')
            body = note + '\n\nCorrection test evidence:\n' + read(ref)
        fields['evidence']=[ref]
    elif role=='retro':
        body='Replay caught a $40 overcount. Keep the two row snapshots with the SQL version. Add a separate late-update case before claiming that coverage.'
        if first_load:
            body = 'Two fresh deliveries passed. Repeating a delivery is a separate requirement.'
        if corrections:
            body = 'Replaying the correction and receiving an older version both preserved $125. Conflicting amounts for the same source version remain untested.'
    else:
        raise ValueError('Unexpected tutorial assignment: '+role+' / '+task)
    return dict(status="complete", summary=summary or (task if role == "documentation-writer" else body.splitlines()[0][:180]),
                artifact=body, questions=[], feedback_responses=[], **({"evidence": []} | fields))
