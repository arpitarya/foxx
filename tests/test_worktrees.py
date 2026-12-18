"""W-307 phase 2 / SR-WORKTREES — the register of this repository's checkouts.

The identity rule, the three sources, de-duplication by real path, every row of
the symlink table, the missing-file exception and the closed key set.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from foxx import worktrees
from foxx.errors import FoxxError


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def main(tmp_path) -> Path:
    root = tmp_path / "main"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@t.test")
    _git(root, "config", "user.name", "t")
    (root / "a.md").write_text("a\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "init")
    return root


def _wt(main: Path, where: Path, branch: str) -> Path:
    _git(main, "worktree", "add", "-q", str(where), "-b", branch)
    return where


def _by_real(rows):
    return {w.real: w for w in rows}


def test_a_missing_file_means_gits_own_list_only(main, tmp_path):
    wt = _wt(main, tmp_path / "wt-a", "a")
    assert not worktrees.config_path(main).exists()
    rows = worktrees.list_all(main)
    assert sorted(w.real for w in rows) == sorted([str(main.resolve()), str(wt.resolve())])
    assert {w.state for w in rows} == {"ok"}
    assert _by_real(rows)[str(wt.resolve())].branch == "a"
    assert _by_real(rows)[str(main.resolve())].sources == ("git",)


def test_the_register_is_read_identically_from_a_linked_worktree(main, tmp_path):
    wt = _wt(main, tmp_path / "wt-a", "a")
    assert worktrees.config_path(wt) == worktrees.config_path(main)
    assert sorted(w.real for w in worktrees.list_all(wt)) == sorted(w.real for w in worktrees.list_all(main))


def test_dirs_lists_one_level_and_paths_names_one(main, tmp_path):
    holder = tmp_path / "holder"
    holder.mkdir()
    a = _wt(main, holder / "wt-a", "a")
    (holder / "not-a-checkout").mkdir()
    b = _wt(main, tmp_path / "solo", "b")
    worktrees.write_default(main)
    worktrees.add(main, str(holder), as_dir=True)
    worktrees.add(main, str(b), as_dir=False)
    rows = _by_real(worktrees.list_all(main))
    assert rows[str(a.resolve())].sources == ("git", "dirs")      # one worktree, two sources, one row
    assert rows[str(b.resolve())].sources == ("git", "paths")
    assert str((holder / "not-a-checkout").resolve()) not in rows


def test_a_symlinked_path_and_its_real_path_are_one_worktree(main, tmp_path):
    wt = _wt(main, tmp_path / "real-wt", "a")
    link = tmp_path / "link-wt"
    link.symlink_to(wt)
    worktrees.add(main, str(link), as_dir=False)
    rows = [w for w in worktrees.list_all(main) if w.real == str(wt.resolve())]
    assert len(rows) == 1 and set(rows[0].sources) == {"git", "paths"}


def test_a_symlinked_dirs_folder_and_a_symlink_inside_it_are_followed_once(main, tmp_path):
    real_holder = tmp_path / "real-holder"
    real_holder.mkdir()
    wt = _wt(main, tmp_path / "elsewhere", "a")
    (real_holder / "via-link").symlink_to(wt)
    holder_link = tmp_path / "holder-link"
    holder_link.symlink_to(real_holder)
    worktrees.add(main, str(holder_link), as_dir=True)
    rows = _by_real(worktrees.list_all(main))
    assert "dirs" in rows[str(wt.resolve())].sources and rows[str(wt.resolve())].state == "ok"


def test_another_repository_is_refused_and_a_missing_path_is_missing(main, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    _git(other, "init", "-q")
    worktrees.add(main, str(other), as_dir=False)
    worktrees.add(main, str(tmp_path / "gone"), as_dir=False)
    worktrees.add(main, str(tmp_path / "broken-link"), as_dir=False)
    (tmp_path / "broken-link").symlink_to(tmp_path / "nowhere")
    rows = {w.written: w.state for w in worktrees.list_all(main)}
    assert rows[str(other)] == "not this repository"
    assert rows[str(tmp_path / "gone")] == "missing"
    assert rows[str(tmp_path / "broken-link")] == "missing"


def test_a_file_with_a_key_missing_or_unknown_or_mistyped_is_a_hard_stop(main):
    path = worktrees.config_path(main)
    path.parent.mkdir(parents=True)
    for text, needle in [
        ("[worktrees]\ndiscover = true\ndirs = []\n", "missing `paths`"),
        ("[worktrees]\ndiscover = true\ndirs = []\npaths = []\nextra = 1\n", "unknown key `extra`"),
        ("[worktrees]\ndiscover = 1\ndirs = []\npaths = []\n", "true or false"),
        ("[worktrees]\ndiscover = true\ndirs = [1]\npaths = []\n", "list of strings"),
        ("[nope]\n", r"needs a \[worktrees\] table"),
        ("[worktrees\n", "worktrees.toml"),
    ]:
        path.write_text(text, encoding="utf-8")
        with pytest.raises(FoxxError, match=needle):
            worktrees.load(main)


def test_add_remove_round_trip_and_doctor_fix_writes_every_key(main):
    assert worktrees.write_default(main) is not None
    assert worktrees.write_default(main) is None                     # never overwrites
    assert "added paths" in worktrees.add(main, "../x", as_dir=False)
    assert "already listed" in worktrees.add(main, "../x", as_dir=False)
    assert worktrees.load(main).paths == ("../x",)
    assert "removed" in worktrees.remove(main, "../x")
    assert "not listed" in worktrees.remove(main, "../x")
    assert worktrees.load(main) == worktrees.Config(True, (), (), True)


def test_the_file_is_in_the_common_dir_so_nothing_in_it_can_be_committed(main, tmp_path):
    wt = _wt(main, tmp_path / "wt-a", "a")
    worktrees.write_default(wt)
    assert worktrees.config_path(main).is_file()
    assert worktrees.config_path(main).is_relative_to(main / ".git")
    status = subprocess.run(["git", "status", "--porcelain"], cwd=main, capture_output=True, text=True).stdout
    assert status == ""


def test_not_a_git_checkout_is_an_error(tmp_path):
    with pytest.raises(FoxxError, match="not inside a git checkout"):
        worktrees.common_dir(tmp_path)
