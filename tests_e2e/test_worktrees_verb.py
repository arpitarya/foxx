"""`foxx worktrees` as a user runs it — the real CLI via subprocess (W-307 phase 2)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from l12_fixtures import config_file, write_config, write_dirs


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def _foxx(root: Path, *argv: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "foxx.cli", *argv], capture_output=True, text=True, encoding="utf-8", cwd=root)


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "main"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@t.test")
    _git(root, "config", "user.name", "t")
    (root / "foxx.toml").write_text("[sources]\n", encoding="utf-8")
    write_dirs(root, "docs\n")
    config_file(root, "pii").write_text("", encoding="utf-8")
    write_config(root)
    (root / "docs").mkdir()
    (root / "docs" / "a.md").write_text("# A\n\nalpha\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    return root


def test_the_verb_lists_adds_and_removes_and_doctor_fix_writes_the_file(tmp_path):
    root = _repo(tmp_path)
    wt = tmp_path / "wt-a"
    _git(root, "worktree", "add", "-q", str(wt), "-b", "a")

    listed = json.loads(_foxx(root, "worktrees", "--json").stdout)
    assert {w["real_path"] for w in listed["worktrees"]} == {str(root.resolve()), str(wt.resolve())}
    assert {w["state"] for w in listed["worktrees"]} == {"ok"}
    assert Path(listed["config"]).as_posix().endswith(".git/foxx/worktrees.toml")

    fixed = _foxx(root, "doctor", "--fix")
    assert "worktrees.toml" in fixed.stderr
    assert Path(listed["config"]).is_file()

    assert _foxx(root, "worktrees", "add", str(tmp_path / "nowhere")).returncode == 0
    doctor = _foxx(root, "doctor").stdout
    assert "worktree register" in doctor and "nowhere" in doctor
    assert "removed" in _foxx(root, "worktrees", "remove", str(tmp_path / "nowhere")).stdout
    assert "worktree register" not in _foxx(root, "doctor").stdout

    from_wt = json.loads(_foxx(wt, "worktrees", "--json").stdout)
    assert from_wt["config"] == listed["config"], "every worktree reads the same register"
