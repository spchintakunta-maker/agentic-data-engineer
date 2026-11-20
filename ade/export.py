"""Explicit local export; no git or publishing side effects."""
import json
from pathlib import Path
from .store import require

def export_project(store,pid,directory):
    p=store.get(pid); directory=Path(directory)
    require(not directory.exists(),'Export directory must be new to avoid overwriting files')
    directory.mkdir(parents=True)
    # Never export active worker capabilities.
    for j in p['jobs']: j.pop('lease',None)
    (directory/'project.json').write_text(json.dumps(p,indent=2))
    artifacts=directory/'artifacts'; artifacts.mkdir()
    for i,a in enumerate(p['artifacts'].values()):
        for v in a['versions']:
            (artifacts/f'{i+1:03d}-v{v["version"]}.md').write_text(f'# {a["title"]}\n\nOwner: {a["owner"]}; artifact: {a["id"]}; version: {v["version"]}\n\n'+v['body'])
    workspace=directory/'workspace'
    for a in p['artifacts'].values():
        if a.get('workspace_path'):
            target=(workspace/a['workspace_path']).resolve()
            require(target.is_relative_to(workspace.resolve()),'Invalid exported workspace path')
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(a['versions'][-1]['body'])
    (directory/'decisions.md').write_text('# Human decisions\n\n'+'\n\n'.join(f'## {e["type"]}\n\n```json\n{json.dumps(e,indent=2)}\n```' for e in p['events'] if e.get('actor')=='human'))
    return {'directory':str(directory.resolve()),'artifacts':len(p['artifacts']),'warning':'Exports can contain source excerpts and project discussions. Inspect before publishing.'}
