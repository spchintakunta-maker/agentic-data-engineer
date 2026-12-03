"""Verify role, skill, workflow and tool linkage without invoking a model."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ade.store import AGENTS,WORKFLOW,ROOT
from ade.tools import SCHEMAS
from ade.orchestration import TASK_TEMPLATES, assignment_targets

def main():
    errors=[]
    assignable = {role for name in AGENTS for role in assignment_targets(name)}
    for key, template in TASK_TEMPLATES.items():
        if template.get('agent') not in assignable:
            errors.append(f'{key}: template owner cannot receive assignments')
        for field in ('title', 'instructions', 'expected_output'):
            if not isinstance(template.get(field), str) or not template[field].strip():
                errors.append(f'{key}: missing {field}')
    sections=['Responsibility','Invoke when','Inputs and context','Outputs','Procedure','Tools and access','Guardrails','Questions and escalation','Done when','Evaluation rubric','Recordkeeping and memory','Example evaluation']
    for name,a in AGENTS.items():
        file=ROOT/'agents'/f'{name}.md'
        if not file.exists(): errors.append(f'Missing {file}'); continue
        text=file.read_text()
        for s in sections:
            if '\n## '+s not in text: errors.append(f'{name}: missing {s}')
        for tool in a['tools']:
            if tool not in SCHEMAS: errors.append(f'{name}: unknown tool {tool}')
        front=text.split('---',2)[1]
        for field in ('tools','skills'):
            declared=next(line.split(':',1)[1].strip() for line in front.splitlines() if line.startswith(field+':'))
            if json.loads(declared)!=a[field]: errors.append(f'{name}: {field} drift')
        seen=set(); parent=name
        while parent:
            if parent in seen: errors.append(f'{name}: parent cycle'); break
            seen.add(parent)
            if parent not in AGENTS: errors.append(f'{name}: unknown parent {parent}'); break
            parent=AGENTS[parent]['parent']
        for skill in a['skills']:
            f=ROOT/'skills'/skill/'SKILL.md'
            if not f.exists() or not f.read_text().startswith('---\nname: '+skill+'\n'): errors.append(f'{name}: missing/malformed skill {skill}')
    for name,profile in WORKFLOW['profiles'].items():
        if set(profile)!=set(WORKFLOW['stages']): errors.append(f'{name}: stage mismatch')
        for stage,roles in profile.items():
            if not roles or not set(roles)<=set(AGENTS): errors.append(f'{name}/{stage}: invalid roles')
    if set(WORKFLOW['gates'])-set(WORKFLOW['stages']): errors.append('Unknown gate')
    if json.loads((ROOT/'config/tools.json').read_text())!=list(SCHEMAS.values()): errors.append('Tool schema registry drift')
    cases=json.loads((ROOT/'evals/cases.json').read_text())
    if len({c['id'] for c in cases})!=len(cases): errors.append('Duplicate evaluation IDs')
    matrix=json.loads((ROOT/'config/requirements.json').read_text())
    for row in matrix:
        for path in row['files']:
            if not (ROOT/path).is_file(): errors.append(row['id']+': missing '+path)
        if not row.get('tests'): errors.append(row['id']+': missing verification mapping')
    print(json.dumps({'status':'failed' if errors else 'passed','agents':len(AGENTS),'skills':len(list((ROOT/'skills').glob('*/SKILL.md'))),'tools':len(SCHEMAS),'requirements':len(matrix),'errors':errors},indent=2))
    raise SystemExit(bool(errors))
if __name__=='__main__': main()
