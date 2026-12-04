"""Human project commands and the JSON service interface."""
from contextlib import redirect_stdout
import argparse
import json
import os
import sys
import shlex
import subprocess
from pathlib import Path
from .store import Store
from .service import Service
from .worktrees import enclosing_home, checked_path, repo_root

def main():
    parser=argparse.ArgumentParser(description='Local model-neutral agentic data engineering workbench')
    parser.add_argument('--home',help='Override the ADE projects root directory')
    parser.add_argument('--source',default=os.getenv('ADE_SOURCE_ROOT'))
    parser.add_argument('--metadata',default=os.getenv('ADE_METADATA_FILE'))
    sub=parser.add_subparsers(dest='command',required=True)
    call=sub.add_parser('call'); call.add_argument('json',nargs='?',default='-')
    sub.add_parser('mcp').add_argument('packet')
    sub.add_parser('worker').add_argument('packet')
    sub.add_parser('catalog')
    serve=sub.add_parser('serve'); serve.add_argument('--port',type=int,default=8765)
    export=sub.add_parser('export'); export.add_argument('project_id', nargs='?'); export.add_argument('directory')
    sub.add_parser("projects", help="List project IDs, goals and worktrees")
    sub.add_parser("path", help="Print the project worktree directory").add_argument("project_id", nargs="?")
    start = sub.add_parser("start", help="Open a new ADE project in this local checkout")
    start.add_argument("goal")
    start.add_argument("--profile")
    start.add_argument("--from-current", action="store_true", help="Build on this project and include its review artifacts")
    create = sub.add_parser("create", help="Start a project and print its ID")
    create.add_argument("goal")
    create.add_argument("--profile")
    create.add_argument("--repo", help="Create an isolated worktree from this local Git repository")
    derive = sub.add_parser("derive", help="Start a project from an existing project")
    derive.add_argument("project_id", help="Parent project ID")
    derive.add_argument("goal")
    derive.add_argument("--copy-artifacts", action="store_true")
    approve = sub.add_parser("approve", help="Record your decision at a project gate")
    approve.add_argument("project_id", nargs="?")
    approve.add_argument("stage")
    approve.add_argument("quote")
    for name, help_text in (("continue", "Work until ADE needs attention"),
                            ("run", "Run the next ready assignment"),
                            ("advance", "Move to the next stage when ready")):
        sub.add_parser(name, help=help_text).add_argument("project_id", nargs="?")
    args=parser.parse_args()
    home = args.home or os.getenv('ADE_PROJECTS_ROOT') or os.getenv('ADE_HOME') or enclosing_home(Path.cwd())
    if args.command == "start":
        checkout = next((p for p in (Path.cwd(), *Path.cwd().parents) if repo_root(p)), None)
        if checkout is None:
            parser.error("Open a local Git checkout and run ade start again.")
        home = home or checkout / ".ade"
    service=Service(Store(home),args.source,args.metadata)
    try:
        if args.command == "start":
            service.source = checkout
            if args.from_current:
                if checkout.parent != service.store.home / "worktrees":
                    raise ValueError("--from-current needs an ADE project worktree")
                parent = service.store.get(checkout.name)
                if not parent.get("worktree") or checked_path(parent["worktree"]) != checkout:
                    raise ValueError("Current directory is outside the parent project")
                request = {"action": "derive", "project_id": parent["id"], "copy_artifacts": True}
            else:
                request = {"action": "create"}
            project = service.call(dict(request, goal=args.goal, profile=args.profile))
            directory = checked_path(project["worktree"])
            print(f"Project: {project['goal']}\nFolder: {directory}", flush=True)
            if sys.stdin.isatty() and sys.stdout.isatty():
                print("Run ade continue to begin work. Type exit to return to your previous shell.", flush=True)
                env = dict(os.environ, ADE_PROJECTS_ROOT=str(service.store.home))
                raise SystemExit(subprocess.call([os.environ.get("SHELL") or "/bin/sh", "-i"],
                                                 cwd=directory, env=env))
            print("To enter this project, run: cd " + shlex.quote(str(directory)))
            return
        if args.command == "create" and args.repo:
            service.source = repo_root(args.repo)
            if service.source is None:
                raise ValueError("--repo must point to the root of a local Git checkout")
        if args.command == "projects":
            for project in service.call({"action": "list"}):
                worktree = project.get("worktree") or {}
                print(project["id"], project["goal"], worktree.get("path", ""), sep="\t")
            return
        if hasattr(args, "project_id") and args.project_id is None:
            for directory in (Path.cwd(), *Path.cwd().parents):
                if directory.parent == service.store.home / "worktrees":
                    candidate = service.store.get(directory.name)
                    if candidate.get("worktree") and checked_path(candidate["worktree"]) == directory:
                        args.project_id = candidate["id"]
                        break
            if args.project_id is None:
                parser.error("Supply a project ID or run inside its ADE worktree. See ade projects.")
        if args.command == "path":
            binding = service.store.get(args.project_id).get("worktree")
            if not binding:
                raise ValueError("This project has no Git worktree")
            print(checked_path(binding))
            return
        if args.command=='mcp':
            import asyncio
            from .mcp_server import serve
            return asyncio.run(serve(service.store, args.packet, args.source, args.metadata))
        if args.command=='worker':
            from .worker import serve_worker
            return serve_worker(service.store, args.packet, args.source, args.metadata)
        if args.command=='serve':
            from .server import LocalServer
            server=LocalServer(service,args.port)
            print(json.dumps({'url':server.origin}),flush=True)
            server.serve_forever(); return
        if args.command in {"create", "derive", "continue", "run", "advance", "approve"}:
            request = {key: value for key, value in vars(args).items()
                       if key not in {"home", "source", "metadata", "command", "repo"}}
            request["action"] = "drive" if args.command == "continue" else args.command
            with redirect_stdout(sys.stderr):
                result = service.call(request)
            if args.command in {"create", "derive"}:
                print(result["id"])
            elif args.command == "approve":
                print(f"Approved {args.stage}.")
            elif args.command == "continue":
                reason = result["reason"]
                if reason == "human_approval":
                    print("Ready for your approval:", result["stage"])
                elif reason == "done":
                    print("Project complete.")
                else:
                    print("Stopped:", reason)
            elif args.command == "advance":
                print("Project stage:", result["stage"])
            else:
                print(result["agent"], result["status"])
            return
        if args.command=='call':
            request = json.loads(sys.stdin.read() if args.json=='-' else args.json)
            # Framework progress belongs on stderr. Keep stdout machine-readable.
            with redirect_stdout(sys.stderr):
                result = service.call(request)
        elif args.command=='catalog': result=service.call({'action':args.command})
        else:
            from .export import export_project
            result=export_project(service.store,args.project_id,Path(args.directory))
        print(json.dumps({'ok':True,'result':result},ensure_ascii=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError) as exc:
        if args.command in {"start", "create", "derive", "continue", "run", "advance", "approve"}:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1)
        print(json.dumps({'ok':False,'error':str(exc)})); raise SystemExit(1)

if __name__=='__main__': main()
