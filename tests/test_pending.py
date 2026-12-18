"""W-307 phase 4 / SR-WORKTREES — what other worktrees have changed, in a lane of its own.

The properties held here: a document another worktree changed (committed on its
branch or not) shows up beside the answer with its changed lines and the result
it would replace; **the asking checkout's own results are byte-identical with and
without the lane (G0)**; two worktrees changing one document are flagged; an
entry clears when this checkout's index catches up; `.foxxignore` is applied to
the other worktree exactly as ingest does.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from l12_fixtures import config_file, write_config, write_dirs

from foxx import pending as pending_mod
from foxx import query
from foxx.derive import build
from foxx.ingest.run import run

FILES = {
    **{f"docs/r{i}.md": f"# Runbook {i}\n\nThe deploy runbook explains restart procedure {i}.\n" for i in range(1, 7)},
    "docs/setup.md": "# Setup\n\nInstall node 18 before anything else.\n",
}


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def _repo(tmp_path: Path) -> Path:
    main = tmp_path / "main"
    main.mkdir()
    _git(main, "init", "-q", "-b", "main")
    _git(main, "config", "user.email", "t@corp.com")
    _git(main, "config", "user.name", "t")
    write_dirs(main, "docs\n")
    (main / "foxx.toml").write_text("[sources]\n", encoding="utf-8")
    (main / ".gitignore").write_text(".foxx/runtime/\n", encoding="utf-8")
    write_config(main)
    config_file(main, "pii").write_text("", encoding="utf-8")
    for rel, body in FILES.items():
        (main / rel).parent.mkdir(parents=True, exist_ok=True)
        (main / rel).write_text(body, encoding="utf-8")
    run(main, refresh_urls=False, full=False)
    build(main)
    _git(main, "add", "-A")
    _git(main, "commit", "-q", "-m", "base")
    return main


def _worktree(main: Path, name: str) -> Path:
    path = main.parent / name
    _git(main, "worktree", "add", "-q", "-b", name, str(path))
    return path


def _ask(root: Path, text: str, *, pending: bool = True):
    results, _ = query.run_query(root, text, 10, force_scan=False, use_tune=True)
    entries = pending_mod.lane(root, text, results, top=10, tune=None, expand="", scope=None) if pending else []
    return results, entries


def _setup(path: Path, body: str = "Install node 20 before anything else. Zanzibar.") -> None:
    (path / "docs" / "setup.md").write_text(f"# Setup\n\n{body}\n", encoding="utf-8")


def test_nothing_pending_is_an_empty_lane_and_the_results_are_the_same(tmp_path):
    main = _repo(tmp_path)
    results, entries = _ask(main, "node version")
    assert entries == []
    plain, _ = _ask(main, "node version", pending=False)
    assert [(r.id, r.score) for r in results] == [(r.id, r.score) for r in plain]


def test_an_uncommitted_edit_in_another_worktree_is_pending_with_its_changed_lines(tmp_path):
    main = _repo(tmp_path)
    other = _worktree(main, "wt-auth")
    _setup(other)
    before, _ = _ask(main, "node version", pending=False)
    results, entries = _ask(main, "node version")
    assert [(r.id, r.score) for r in results] == [(r.id, r.score) for r in before]  # G0
    assert [e["doc"] for e in entries] == ["file:docs/setup.md"]
    entry = entries[0]
    assert (entry["label"], entry["worktree"], entry["branch"]) == ("pending", "wt-auth", "wt-auth")
    assert entry["replaces"] is not None and entry["replaces"]["title"] == "Setup"
    assert "-Install node 18 before anything else." in entry["change"]
    assert "+Install node 20 before anything else. Zanzibar." in entry["change"]
    assert entry["clash"] == []
    text = "\n".join(pending_mod.render(entries))
    assert "pending in wt-auth" in text and "not merged" in text and "+Install node 20" in text


def test_a_change_committed_on_the_other_branch_is_pending_too(tmp_path):
    main = _repo(tmp_path)
    other = _worktree(main, "wt-auth")
    _setup(other)
    _git(other, "commit", "-q", "-am", "node 20")
    _, entries = _ask(main, "node version")
    assert [e["doc"] for e in entries] == ["file:docs/setup.md"]


def test_a_worktree_whose_changes_carry_no_query_word_is_not_scored(tmp_path):
    main = _repo(tmp_path)
    other = _worktree(main, "wt-auth")
    _setup(other)
    _, entries = _ask(main, "restart procedure")
    assert entries == []


def test_a_document_only_another_worktree_has_is_listed_as_not_in_the_results(tmp_path):
    main = _repo(tmp_path)
    other = _worktree(main, "wt-new")
    (other / "docs" / "zanzibar.md").write_text("# Zanzibar\n\nThe zanzibar failover guide.\n", encoding="utf-8")
    results, entries = _ask(main, "zanzibar failover")
    assert results == []
    assert [(e["doc"], e["replaces"]) for e in entries] == [("file:docs/zanzibar.md", None)]
    assert entries[0]["change"] == ["(new document in this worktree)"]


def test_the_entry_clears_when_this_checkouts_index_catches_up(tmp_path):
    main = _repo(tmp_path)
    other = _worktree(main, "wt-auth")
    _setup(other)
    assert _ask(main, "node version")[1]
    _setup(main)  # the change lands here: the bytes are now the same ...
    run(main, refresh_urls=False, full=False)  # ... and indexed
    build(main)
    assert _ask(main, "node version")[1] == []


def test_two_worktrees_changing_one_document_differently_clash(tmp_path):
    main = _repo(tmp_path)
    _setup(_worktree(main, "wt-a"), "Install node 20 first.")
    _setup(_worktree(main, "wt-b"), "Install node 22 first.")
    _, entries = _ask(main, "node version")
    assert {(e["worktree"], tuple(e["clash"])) for e in entries} == {("wt-a", ("wt-b",)), ("wt-b", ("wt-a",))}
    assert all("conflicts with" in "\n".join(pending_mod.render([e])) for e in entries)


def test_two_worktrees_with_the_same_change_do_not_clash(tmp_path):
    main = _repo(tmp_path)
    _setup(_worktree(main, "wt-a"))
    _setup(_worktree(main, "wt-b"))
    _, entries = _ask(main, "node version")
    assert [e["clash"] for e in entries] == [[], []]


def test_an_ignored_path_in_the_other_worktree_is_never_read(tmp_path):
    main = _repo(tmp_path)
    (main / ".foxx").mkdir(exist_ok=True)
    (main / ".foxx" / ".foxxignore").write_text("docs/secret/\n", encoding="utf-8")
    _git(main, "add", "-A")
    _git(main, "commit", "-q", "-m", "ignore")
    other = _worktree(main, "wt-auth")
    (other / "docs" / "secret").mkdir()
    (other / "docs" / "secret" / "key.md").write_text("# Key\n\nThe zanzibar key.\n", encoding="utf-8")
    _, entries = _ask(main, "zanzibar key")
    assert entries == []


def test_lockmaster_adds_the_item_and_status_when_it_is_there_and_nothing_when_it_is_not(tmp_path):
    main = _repo(tmp_path)
    other = _worktree(main, "wt-auth")
    _setup(other)
    assert _ask(main, "node version")[1][0]["item"] is None
    changes = main / ".git" / "lockmaster" / "changes"
    changes.mkdir(parents=True)
    (changes / "W-901.json").write_text(
        json.dumps({"item": "W-901", "status": "queued", "worktree": str(other), "updated": 1}), encoding="utf-8"
    )
    (changes / "broken.json").write_text("not json", encoding="utf-8")
    entry = _ask(main, "node version")[1][0]
    assert (entry["item"], entry["status"]) == ("W-901", "queued")
    assert "(W-901, queued)" in "\n".join(pending_mod.render([entry]))


def test_inside_a_worktree_main_is_the_other_direction(tmp_path):
    main = _repo(tmp_path)
    other = _worktree(main, "wt-auth")
    _setup(main)  # main's uncommitted copy differs from the worktree's committed index
    _, entries = _ask(other, "node version")
    assert [(e["label"], e["worktree"]) for e in entries] == [("main", "main")]
    assert "main says this" in "\n".join(pending_mod.render(entries))


def test_a_repository_that_is_not_a_git_checkout_has_an_empty_lane(tmp_path):
    root = tmp_path / "plain"
    root.mkdir()
    assert pending_mod.lane(root, "x", [], top=5, tune=None, expand="", scope=None) == []
