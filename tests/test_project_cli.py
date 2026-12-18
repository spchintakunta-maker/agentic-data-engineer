import io
import json
import shlex
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from ade.cli import main
from ade.store import Store


class ProjectCommandTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = directory.name

    def command(self, *args):
        output = io.StringIO()
        with patch("sys.argv", ["ade", "--home", self.home, *args]), redirect_stdout(output):
            main()
        return output.getvalue().strip()

    def test_create_derive_and_gate_checks(self):
        parent = self.command("create", "--profile", "pipeline", "Build an orders report")
        child = self.command("derive", parent, "--copy-artifacts", "Handle retries")
        store = Store(self.home)
        self.assertEqual(store.get(child)["lineage"]["parent_project"], parent)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.command("approve", child, "requirements", "Accept the requirements")
        self.assertFalse(store.get(child)["approvals"])
        with patch.dict("os.environ", ADE_RUNNER="plugin:missing-test-runner"):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.command("continue", child)
        self.assertEqual(store.get(child)["jobs"][0]["status"], "queued")

    def test_claude_creates_a_project_and_starts_with_its_assignment_command(self):
        from contextlib import chdir

        with chdir(self.home), patch("ade.cli.shutil.which", return_value="/bin/claude"), \
                patch("ade.cli.subprocess.call", return_value=0) as run:
            with self.assertRaises(SystemExit) as result:
                self.command("claude", "--title", "Safe order retries", "Make order retries safe")
        self.assertEqual(result.exception.code, 0)
        project, = Store(self.home).list()
        self.assertEqual(project["goal"], "Make order retries safe")
        self.assertEqual(project["title"], "Safe order retries")
        executable, prompt = run.call_args.args[0]
        self.assertEqual(executable, "/bin/claude")
        self.assertIn(project["id"], prompt)
        handoff_line = prompt.splitlines()[1].removeprefix("Request its next assignment with: ")
        command = shlex.split(handoff_line)
        self.assertEqual(command[1:6], ["-m", "ade", "--home", str(Path(self.home).resolve()), "call"])
        packet = json.loads(self.command(*command[5:]))["result"]
        self.assertEqual(packet["project_id"], project["id"])
        self.assertEqual(packet["agent"], "coordinator-agent")

    def test_claude_opens_existing_project_and_preserves_its_exit_code(self):
        project_id = self.command("create", "Keep the existing requirements")
        with patch("ade.cli.shutil.which", return_value="/bin/claude"), \
                patch("ade.cli.subprocess.call", return_value=7) as run:
            with self.assertRaises(SystemExit) as result:
                self.command("claude", "--project", project_id)
            self.assertEqual(result.exception.code, 7)
            self.assertIn(project_id, run.call_args.args[0][1])
            run.reset_mock()
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.command("claude", "--project", "unknown")
            run.assert_not_called()
        self.assertEqual([p["id"] for p in Store(self.home).list()], [project_id])

    def test_claude_missing_does_not_create_a_project(self):
        with patch("ade.cli.shutil.which", return_value=None), redirect_stderr(io.StringIO()) as error:
            with self.assertRaises(SystemExit):
                self.command("claude", "Make order retries safe")
        self.assertIn("Claude Code is required", error.getvalue())
        self.assertFalse((Path(self.home) / "state.db").exists())

    def test_worktrees_isolate_two_projects_and_infer_current_project(self):
        from contextlib import chdir
        from pathlib import Path
        import subprocess
        from ade.tools import Broker

        repo = Path(self.home) / "source"
        repo.mkdir()
        def git(*args):
            return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()
        git("init", "-q")
        model = repo / "orders.sql"
        model.write_text("select 1")
        git("add", "orders.sql")
        git("-c", "user.name=Test", "-c", "user.email=test@example.org",
            "commit", "-qm", "Initial model")
        branch = git("branch", "--show-current")
        model.write_text("unfinished main edit")
        first = self.command("create", "--repo", str(repo), "Orders retry")
        second = self.command("create", "--repo", str(repo), "Orders corrections")
        a, b = (Path(self.command("path", pid)) for pid in (first, second))
        store = Store(self.home)
        writer = Broker(store, first, {"id":"writer","agent":"sql-builder-agent","stage":"build"})
        writer.call("write_workspace", {"path":"orders.sql", "text":"select 2"})
        for pid, expected in [(first, "select 2"), (second, "select 1")]:
            reader = Broker(store, pid, {"id":"reader","agent":"code-discovery-agent"}, source=repo)
            self.assertEqual(reader.call("read_source", {"path":"orders.sql"})["text"], expected)
        self.assertEqual(model.read_text(), "unfinished main edit")
        self.assertEqual(git("branch", "--show-current"), branch)
        self.assertIn(str(b), self.command("projects"))
        (a / "models").mkdir()
        with chdir(a / "models"):
            self.assertEqual(Path(self.command("path")), a)
            child = self.command("derive", first, "Explore dependencies")
            self.assertNotIn(self.command("path", child), [str(a), str(b)])
        with chdir(a / "models"), patch("sys.stdin.isatty", return_value=False):
            self.command("start", "--from-current", "Extend the first project")
        enhancement = next(p for p in store.list() if p["goal"] == "Extend the first project")
        self.assertEqual(enhancement["lineage"]["parent_project"], first)
        self.assertTrue(any(asset.get("origin") for asset in enhancement["artifacts"].values()))
        with chdir(repo), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.command("start", "--from-current", "Missing parent")
        (a / "link.sql").symlink_to(model)
        with self.assertRaises(ValueError):
            writer.call("write_workspace", {"path":"link.sql", "text":"bad"})
        git("worktree", "remove", str(b))
        with self.assertRaises(ValueError):
            reader.call("read_source", {"path":"orders.sql"})

    def test_failed_worktree_creation_has_no_project(self):
        from pathlib import Path
        import subprocess
        repo = Path(self.home) / "empty"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.command("create", "--repo", str(repo), "Build a report")
        self.assertEqual(Store(self.home).list(), [])

    def test_start_from_subdirectory_opens_project_shell(self):
        from contextlib import chdir
        from pathlib import Path
        import subprocess
        repo = Path(self.home) / "pipeline"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=Test", "-c",
                        "user.email=test@example.org", "commit", "--allow-empty", "-qm", "Base"], check=True)
        models = repo / "models"
        models.mkdir()
        with chdir(models), patch("sys.stdin.isatty", return_value=True), \
                patch("ade.cli.subprocess.call", return_value=0) as shell:
            output = io.StringIO()
            output.isatty = lambda: True
            with redirect_stdout(output), patch("sys.argv", ["ade", "--home", self.home, "start", "Fix orders"]), \
                    self.assertRaises(SystemExit) as result:
                main()
        self.assertEqual(result.exception.code, 0)
        project, = Store(self.home).list()
        self.assertEqual(shell.call_args.kwargs["cwd"], Path(project["worktree"]["path"]))
        self.assertEqual(shell.call_args.kwargs["env"]["ADE_PROJECTS_ROOT"], str(Path(self.home).resolve()))
