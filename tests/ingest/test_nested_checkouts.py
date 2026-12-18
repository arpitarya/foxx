"""W-307 phase 1 / SR-LAW-16 — foxx never indexes another checkout from here.

A worktree or a clone nested in a listed folder is not walked; a listed path that
really lies in another checkout (through a symlink) is skipped with a stderr note
and never written to `.foxx/.foxxignore`; `foxx doctor` names it.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from l12_fixtures import config_file, sources_path, write_config, write_dirs

from foxx import health
from foxx.acquire import gitdir


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "main"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@t.test")
    _git(root, "config", "user.name", "t")
    (root / "docs").mkdir()
    (root / "docs" / "a.md").write_text("# A\n\nalpha\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "init")
    return root


def _locs(root: Path, entries: list[str]) -> list[str]:
    walked, _ = gitdir.walk_sources(root, entries)
    return [f.rel_path for f in walked]


def test_a_worktree_nested_in_a_listed_folder_is_not_walked(tmp_path):
    root = _repo(tmp_path)
    _git(root, "worktree", "add", "-q", str(root / "docs" / "wt-inside"), "-b", "side")
    assert _locs(root, ["docs"]) == ["docs/a.md"]


def test_a_clone_nested_in_a_listed_folder_is_not_walked(tmp_path):
    root = _repo(tmp_path)
    nested = root / "docs" / "vendored"
    nested.mkdir()
    _git(nested, "init", "-q")
    (nested / "b.md").write_text("# B\n", encoding="utf-8")
    assert _locs(root, ["docs"]) == ["docs/a.md"]


def test_a_listed_symlink_into_a_worktree_is_skipped_and_said_so(tmp_path, capsys):
    root = _repo(tmp_path)
    wt = tmp_path / "elsewhere"
    _git(root, "worktree", "add", "-q", str(wt), "-b", "side")
    (root / "linked").symlink_to(wt / "docs")
    assert gitdir.another_checkout(root, root / "linked") == wt.resolve()
    assert _locs(root, ["docs", "linked"]) == ["docs/a.md"]
    err = capsys.readouterr().err
    assert "linked" in err and "another checkout of this repository" in err
    assert not (root / ".foxx" / ".foxxignore").exists(), "the skip is never written down"


def test_a_path_in_this_checkout_is_not_another(tmp_path):
    root = _repo(tmp_path)
    assert gitdir.another_checkout(root, root / "docs") is None
    assert gitdir.another_checkout(root, root / "docs" / "a.md") is None
    wt = tmp_path / "wt"
    _git(root, "worktree", "add", "-q", str(wt), "-b", "side")
    assert gitdir.another_checkout(wt, wt / "docs") is None      # a worktree is its own checkout
    assert gitdir.another_checkout(wt, root / "docs") == root.resolve()


def test_doctor_names_a_listed_path_in_another_checkout(tmp_path):
    root = _repo(tmp_path)
    wt = tmp_path / "elsewhere"
    _git(root, "worktree", "add", "-q", str(wt), "-b", "side")
    (root / "linked").symlink_to(wt / "docs")
    (root / "foxx.toml").write_text("[sources]\n", encoding="utf-8")
    write_dirs(root, "docs\n")
    write_config(root)
    config_file(root, "pii").write_text("", encoding="utf-8")
    path = sources_path(root)
    path.write_text("paths:\n  include:\n    - docs\n    - linked\n", encoding="utf-8")
    check = health._another_checkout(root)
    assert check is not None and not check.ok and "linked" in check.detail
