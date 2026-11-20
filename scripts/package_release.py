"""Package explicit public source allowlist; never include runtime state."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DIRS={'ade','agents','skills','config','web','tests','evals','examples','scripts','docs','.github'}
FILES={'README.md','LICENSE','CONTRIBUTING.md','SECURITY.md','AGENTS.md','.gitignore','pyproject.toml','CHANGELOG.md','setup.py','MANIFEST.in'}

def main():
    target=Path(sys.argv[1] if len(sys.argv)>1 else ROOT.parent/'agentic-data-engineer.zip').resolve()
    entries=[]
    for p in ROOT.rglob('*'):
        rel=p.relative_to(ROOT)
        if not p.is_file() or p.is_symlink() or '__pycache__' in rel.parts or p.suffix=='.pyc': continue
        if rel.parts[0] not in DIRS and str(rel) not in FILES: continue
        if any(x in rel.parts for x in ('.ade','.env','.git','.venv')): continue
        entries.append(p)
    target.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(entries): z.write(p,'agentic-data-engineer/'+str(p.relative_to(ROOT)))
    print(json.dumps({'file':str(target),'files':len(entries),'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}))
if __name__=='__main__': main()
