"""Run bounded, deterministic demo workers through ADE's normal service interface."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from ade.service import Service
from ade.store import Store, WORKFLOW

DEMO = Path(__file__).resolve().parent
GOAL = 'Orders replay tutorial: retry a batch without changing revenue'


def assign(key, agent, stage, task, **options):
    return dict(key=key, agent=agent+'-agent', stage=stage, task=task, acceptance=task, **options)


def replay(sql, version):
    strategy = {1: 'append', 2: 'delete+insert'}[version]
    python = Path(os.environ['DEMO_DBT_PYTHON']).absolute()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for filename in ('dbt_project.yml', 'profiles.yml', 'replay.py'):
            shutil.copy(DEMO/filename, root)
        shutil.copytree(DEMO/'seeds', root/'seeds')
        (root/'models').mkdir()
        (root/'models/fct_orders.sql').write_text(sql)
        report = root/'report.json'
        proc = subprocess.run([str(python), str(root/'replay.py'), '--check', strategy,
                               '--report', str(report)], capture_output=True, text=True,
                              env=dict(os.environ, PATH=str(Path(os.environ['DEMO_DBT_PYTHON']).parent)
                                       + os.pathsep + os.environ['PATH']))
        if not report.exists():
            raise RuntimeError('dbt did not produce evidence.\n'+(proc.stdout+proc.stderr)[-3000:])
        data = json.loads(report.read_text())[strategy]
        rows = [[1010, 80], [1042, 40]]
        before = dict(rows=rows, revenue=120)
        after = dict(rows=rows+[[1042, 40]], revenue=160) if version==1 else before
        if proc.returncode != int(version==1) or data != dict(before_retry=before, after_retry=after):
            raise RuntimeError('Unexpected replay result: '+json.dumps(data))
        return data


def work(service, pid, stop_at_revision=False):
    def call(action, **args):
        return service.call(dict(action=action, project_id=pid, **args))

    for _ in range(60):
        project = call('get')
        stage = project['stage']
        if project['status']=='done':
            print('Project complete. Open the documentation writer, testing lead and retro artifacts.')
            return
        if not project['runnable_jobs']:
            if stage in WORKFLOW['gates'] and not project['approvals'].get(stage):
                print('Ready for your approval: '+stage)
                return
            call('advance')
            continue

        job = call('handoff')
        role = job['agent'].removesuffix('-agent')
        ctx = job['context']
        task = ctx['task']
        auth = dict(job_id=job['job_id'], lease=job['lease'])
        def tool(name, **args):
            return call('tool', **auth, name=name, arguments=args)
        def read(ref):
            return tool('read_artifact', artifact_id=ref['artifact_id'], version=ref['version'])['body']
        fields = {}
        try:
            if role=='coordinator' and stage=='requirements':
                body='Keep one row per order_id. Replaying batch 2 must preserve both rows and $120 revenue.'
                fields['assignments']=[
                    assign('discover','discovery-lead','discover','Inspect the orders source.'),
                    assign('design','architect','design','Plan the orders contract.'),
                    assign('plan','development-lead','task-plan','Plan the implementation and review.')]
            elif role=='discovery-lead':
                body='Trace the batch filter and identify the retry strategy.'
                fields['assignments']=[assign('source','code-discovery','discover',body)]
            elif role=='code-discovery':
                body='The model filters by batch and uses order_id as its key.\n\n'+tool('read_source',path='models/fct_orders.sql')['text']
            elif role=='architect' and not ctx.get('dependency_results'):
                body='Assess the consumer impact before approving the order grain.'
                fields['assignments']=[assign('impact','change-impact','design',body),
                    assign('contract','architect','design','Finalize the orders contract.',depends_on=['impact'])]
            elif role=='change-impact':
                body='A duplicate order changes both row counts and total revenue. Check both after replay.'
            elif role=='architect':
                body='Use one row per order_id. Replace an existing order on retry and compare both snapshots.'
            elif role=='development-lead' and stage=='task-plan':
                body='Assign a builder and an independent reviewer.'
                fields['assignments']=[assign('plan','task-planner','task-plan',body)]
            elif role=='task-planner':
                body='Build the orders model, then review its exact version.'
                fields['assignments']=[assign('build','sql-builder','build','Maintain one row per order.'),
                    assign('review','sql-review','build','Review orders replay.',depends_on=['build'],
                           template_id='review_sql_replay')]
            elif role=='sql-builder':
                fixed=bool(ctx['assignment'].get('revision_request'))
                strategy='delete+insert' if fixed else 'append'
                sql=tool('read_source',path='models/fct_orders.sql')['text'].replace("var('strategy')",repr(strategy))
                body=json.dumps(tool('write_workspace',path='models/fct_orders.sql',text=sql))
            elif role=='testing-lead' and ctx.get('validation_inputs'):
                ref=next(iter(ctx['validation_inputs'].values()))['files'][0]
                data=replay(read(ref),ref['version'])
                failed=ref['version']==1
                evidence=dict(sql=ref,report=data)
                fields.update(validation_outcome='needs_fix' if failed else 'passed',evidence=[evidence])
                body=json.dumps(evidence,indent=2)
                if failed:
                    tool('request_handoff',target='development-lead-agent',kind='consultation',
                         task='Replay duplicated order 1042. Route the correction through build review.',
                         artifact_ids=[ref['artifact_id']])
            elif role in ('development-lead','testing-lead') and ctx.get('handoff'):
                body='The assigned SQL review will request the keyed revision. Verify the revised version before approval.'
            elif role=='sql-review':
                dep,=ctx['dependency_results']
                ref=json.loads(read(dep))
                data=replay(read(ref),ref['version'])
                body=json.dumps(dict(sql=ref,report=data),indent=2)
                if ref['version']==1:
                    fields['request_changes']=dict(job_id=dep['job_id'],version=dep['version'],
                                                   reason='Replay duplicated order 1042. Replace rows by order_id.')
            elif role=='coordinator' and stage=='validate':
                body='Review the testing lead’s versioned replay evidence before release.'
            elif role=='coordinator' and stage=='release':
                body='Prepare the pipeline guide and on-call runbook for review.'
                fields['assignments']=[assign('guide','documentation-writer','release','Publish the pipeline guide.'),
                    assign('runbook','documentation-writer','release','Publish the on-call runbook.')]
            elif role=='documentation-writer':
                name='RUNBOOK.md' if 'runbook' in task else 'README.md'
                evidence=next(j for j in project['jobs'] if j.get('completion',{}).get('validation_outcome')=='passed')
                ref=dict(artifact_id=evidence['artifact'],version=evidence['artifact_version'])
                body=(DEMO/name).read_text()+'\n\n## Evidence from this run\n\n'+read(ref)
                fields['evidence']=[ref]
            elif role=='retro':
                body='Replay caught a $40 overcount. Keep the two row snapshots with the SQL version. Add a separate late-update case before claiming that coverage.'
            else:
                raise ValueError('Unexpected tutorial assignment: '+role+' / '+task)
            call('complete',**auth,result=dict(status='complete',summary=task if role=='documentation-writer' else body.splitlines()[0][:180],
                 artifact=body,questions=[],feedback_responses=[],**({'evidence':[]}|fields)))
            print(stage+' · '+role+' · '+str(fields.get('validation_outcome','complete')),flush=True)
            if stop_at_revision and 'request_changes' in fields:
                print('The reviewer requested a revision. Inspect SQL version 1, then run work again.')
                return
        except Exception as exc:
            call('complete',**auth,result=dict(status='blocked',summary='Tutorial worker stopped',
                 artifact=str(exc),questions=[],feedback_responses=[],evidence=[]))
            raise
    raise RuntimeError('Tutorial exceeded its work limit')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='action',required=True)
    commands.add_parser('start')
    worker = commands.add_parser('work')
    worker.add_argument('project')
    worker.add_argument('--stop-at-revision', action='store_true')
    approve=commands.add_parser('approve')
    for key in ('project','stage','decision'):
        approve.add_argument(key)
    args=parser.parse_args()
    service=Service(Store(),source=DEMO)
    if args.action=='start':
        print(service.call(dict(action='create',goal=GOAL,profile='pipeline'))['id'])
        return
    if service.store.get(args.project)['goal']!=GOAL:
        raise ValueError('Use a project created by this tutorial.')
    if args.action=='work':
        work(service,args.project,args.stop_at_revision)
    else:
        service.call(dict(action='approve',project_id=args.project,stage=args.stage,quote=args.decision))
        print('Approved '+args.stage)


if __name__=='__main__':
    main()
