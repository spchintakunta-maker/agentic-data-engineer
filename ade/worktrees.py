"""Project-owned Git working directories."""
from contextlib import contextmanager
from pathlib import Path
import subprocess


def git(directory, *args):
    result = subprocess.run(
        ["git", "-C", str(directory), *args], text=True, capture_output=True
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or "Git command failed")
    return result.stdout.strip()


def repo_root(source):
    """A configured repo root opts in. Keep scoped source directories scoped."""
    if not source:
        return None
    path = Path(source).expanduser().resolve()
    return path if (path / ".git").exists() else None


@contextmanager
def new_worktree(home, project_id, repo):
    base = git(repo, "rev-parse", "--verify", "HEAD^{commit}")
    path = home / "worktrees" / project_id
    path.parent.mkdir(parents=True, exist_ok=True)
    branch = "ade/" + project_id
    git(repo, "worktree", "add", "-b", branch, str(path), base)
    try:
        yield dict(path=str(path), branch=branch, base=base, source=str(repo))
    except Exception:
        # Registration failed before the project became visible.
        git(repo, "worktree", "remove", str(path))
        git(repo, "branch", "-d", branch)
        raise


def checked_path(binding):
    path = Path(binding["path"])
    if not (path / ".git").is_file() or git(path, "symbolic-ref", "--short", "HEAD") != binding["branch"]:
        raise ValueError(f"Restore project worktree {path} on branch {binding['branch']}")
    return path


def enclosing_home(directory):
    for path in (directory, *directory.parents):
        if path.parent.name == "worktrees" and (path.parent.parent / "state.db").is_file():
            return path.parent.parent
    return None
