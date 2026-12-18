"""Human project commands and the JSON service interface."""
from contextlib import redirect_stdout
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from .store import Store
from .service import Service
from .worktrees import enclosing_home, checked_path, repo_root

def launch_claude(executable, service, args):
    if args.project:
        project = service.call({"action": "get", "project_id": args.project})
    else:
        service.source = service.source or repo_root(Path.cwd())
        project = service.call({"action": "create", "goal": args.goal, "title": args.title, "require_e2e": args.require_e2e})

    project_id = project["id"]
    command = [sys.executable, "-m", "ade", "--home", str(service.store.home)]
    for option, path in (("--source", service.source), ("--metadata", service.metadata)):
        if path:
            command.extend([option, str(Path(path).expanduser().resolve())])
    ade = shlex.join(command)
    handoff = shlex.quote(json.dumps({"action": "handoff", "project_id": project_id}))
    prompt = (
        f"Work on ADE project {project_id} only. It already exists.\n"
        f"Request its next assignment with: {ade} call {handoff}\n"
        "Save the response to a private temporary packet outside the repository. "
        f"Use {ade} worker with the packet path and newline-delimited JSON on stdin. "
        "Read the assignment from the packet. Follow its role and use only its scoped "
        "ADE tools. Submit the result with the worker's complete action. "
        "Remove the packet after submitting. Repeat for ready assignments in the current stage. "
        "If ADE stops giving assignments, tell the user what needs attention in the dashboard. "
        "Leave answers, reviews, approvals, retries, and stage advances to the user. "
        "Wait for the user to ask you to continue. Do not commit, push, or deploy."
    )
    print(f"Project: {project['title']}\nProject ID: {project_id}", flush=True)
    return subprocess.call([executable, prompt])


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
    create.add_argument("--title", help="Short project name")
    create.add_argument("--repo", help="Create an isolated worktree from this local Git repository")
    claude = sub.add_parser("claude", help="Open Claude Code for a new or existing ADE project")
    target = claude.add_mutually_exclusive_group(required=True)
    target.add_argument("goal", nargs="?", help="Create a project with this goal")
    target.add_argument("--project", metavar="ID", help="Open an existing project")
    claude.add_argument("--title", help="Short name for a new project")
    derive = sub.add_parser("derive", help="Start a project from an existing project")
    derive.add_argument("project_id", help="Parent project ID")
    derive.add_argument("goal")
    derive.add_argument("--copy-artifacts", action="store_true")
    for command in (start, create, claude, derive):
        command.add_argument("--require-e2e", action="store_true", default=None if command is derive else False,
                             help="Require a test plan and end-to-end evidence for outcomes and risks")
    approve = sub.add_parser("approve", help="Record your decision at a project gate")
    approve.add_argument("project_id", nargs="?")
    approve.add_argument("stage")
    approve.add_argument("quote")
    for name, help_text in (("continue", "Work until ADE needs attention"),
                            ("run", "Run the next ready assignment"),
                            ("advance", "Move to the next stage when ready")):
        sub.add_parser(name, help=help_text).add_argument("project_id", nargs="?")
    args=parser.parse_args()
    if args.command == "claude":
        if args.project and (args.title is not None or args.require_e2e):
            parser.error("--title and --require-e2e are for a new project. Use the dashboard for an existing project.")
        claude_executable = shutil.which("claude")
        if claude_executable is None:
            parser.error("Claude Code is required. Install it and make sure 'claude' is on your PATH.")
    home = args.home or os.getenv('ADE_PROJECTS_ROOT') or os.getenv('ADE_HOME') or enclosing_home(Path.cwd())
    if args.command == "start":
        checkout = next((p for p in (Path.cwd(), *Path.cwd().parents) if repo_root(p)), None)
        if checkout is None:
            parser.error("Open a local Git checkout and run ade start again.")
        home = home or checkout / ".ade"
    service=Service(Store(home),args.source,args.metadata)
    try:
        if args.command == "claude":
            raise SystemExit(launch_claude(claude_executable, service, args))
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
            if args.require_e2e:
                request["require_e2e"] = True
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
                elif reason == "acceptance_coverage":
                    print(*result["detail"], sep="\n")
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
        if args.command in {"claude", "start", "create", "derive", "continue", "run", "advance", "approve"}:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1)
        print(json.dumps({'ok':False,'error':str(exc)})); raise SystemExit(1)

if __name__=='__main__': main()
