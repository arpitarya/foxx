"""W-307 phase 1 — hooks install where git RUNS them, from a linked worktree too."""

from __future__ import annotations

import subprocess
from pathlib import Path

from foxx.maintain import hooks


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "main"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@t.test")
    _git(root, "config", "user.name", "t")
    (root / "a.txt").write_text("a\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "init")
    return root


def test_a_linked_worktree_installs_into_the_common_hooks_dir(tmp_path):
    root = _repo(tmp_path)
    wt = tmp_path / "wt"
    _git(root, "worktree", "add", "-q", str(wt), "-b", "side")
    git_runs = Path(_git(wt, "rev-parse", "--path-format=absolute", "--git-path", "hooks"))
    assert hooks._hooks_dir(wt).resolve() == git_runs.resolve()
    assert hooks._hooks_dir(wt).resolve() == hooks._hooks_dir(root).resolve()


def test_core_hooks_path_wins_and_a_relative_one_is_relative_to_the_checkout(tmp_path):
    root = _repo(tmp_path)
    _git(root, "config", "core.hooksPath", ".githooks")
    assert hooks._hooks_dir(root) == (root / ".githooks").resolve()
