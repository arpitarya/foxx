"""`foxx ask` and the pending lane as a user runs them — the real CLI via subprocess (W-307 phase 4)."""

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
    (root / ".gitignore").write_text(".foxx/runtime/\n", encoding="utf-8")
    write_dirs(root, "docs\n")
    config_file(root, "pii").write_text("", encoding="utf-8")
    write_config(root)
    (root / "docs").mkdir()
    (root / "docs" / "setup.md").write_text("# Setup\n\nInstall node 18 before anything else.\n", encoding="utf-8")
    for i in range(1, 5):
        (root / "docs" / f"r{i}.md").write_text(f"# Runbook {i}\n\nThe deploy runbook explains restart {i}.\n", encoding="utf-8")
    assert _foxx(root, "ingest").returncode == 0
    assert _foxx(root, "build").returncode == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    return root


def test_ask_shows_another_worktrees_unmerged_change_in_a_lane_of_its_own(tmp_path):
    root = _repo(tmp_path)
    other = tmp_path / "wt-auth"
    _git(root, "worktree", "add", "-q", str(other), "-b", "auth")
    (other / "docs" / "setup.md").write_text("# Setup\n\nInstall node 20 before anything else.\n", encoding="utf-8")

    text = _foxx(root, "ask", "node version")
    assert text.returncode == 0, text.stderr
    assert "pending in wt-auth" in text.stdout and "not merged" in text.stdout
    assert "+Install node 20 before anything else." in text.stdout
    head = text.stdout.split("pending in other worktrees")[0]
    assert "(docs/setup.md)" in head, "the committed answer is still the answer"

    as_json = json.loads(_foxx(root, "ask", "node version", "--json").stdout)
    assert [e["worktree"] for e in as_json["pending"]] == ["wt-auth"]
    assert as_json["pending"][0]["label"] == "pending"
    assert all("pending" not in r for r in as_json["results"])

    off = json.loads(_foxx(root, "ask", "node version", "--json", "--no-pending").stdout)
    assert "pending" not in off
    assert off["results"] == as_json["results"], "the lane never moves a result"
    assert "pending" not in _foxx(root, "ask", "node version", "--no-pending").stdout


def test_lexical_and_find_never_show_the_lane(tmp_path):
    root = _repo(tmp_path)
    other = tmp_path / "wt-auth"
    _git(root, "worktree", "add", "-q", str(other), "-b", "auth")
    (other / "docs" / "setup.md").write_text("# Setup\n\nInstall node 20 before anything else.\n", encoding="utf-8")
    for verb in ("lexical", "find"):
        out = _foxx(root, verb, "node version", "--json")
        assert out.returncode == 0, out.stderr
        assert "pending" not in json.loads(out.stdout), verb


def test_a_repository_with_no_other_worktree_prints_exactly_what_it_did_before(tmp_path):
    root = _repo(tmp_path)
    plain = _foxx(root, "ask", "node version")
    assert "pending" not in plain.stdout
    assert "pending" not in json.loads(_foxx(root, "ask", "node version", "--json").stdout)
