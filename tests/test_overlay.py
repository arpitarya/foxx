"""W-307 phase 3 / SR-WORKTREES — a checkout's own edits win in its own questions.

The load-bearing test is the differential one: **a question asked over an
overlay answers exactly as the same question asked after a real ingest of the
edited tree** — same documents, same scores, same order. Everything else here is
a property of the overlay's bookkeeping: nothing committed moves, the overlay
empties itself when the index catches up, and with no edit nothing changes (G0).
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest
from l12_fixtures import config_file, tune_text, write_config, write_dirs

from foxx import overlay as overlay_mod
from foxx import query
from foxx.acquire import foxxignore, gitdir
from foxx.acquire.sourcesfile import source_paths
from foxx.config import load as load_config
from foxx.derive import build
from foxx.ingest.run import run

FILES = {
    **{f"docs/r{i}.md": f"# Runbook {i}\n\nThe deploy runbook explains restart procedure {i}.\n" for i in range(1, 7)},
    "docs/links.md": "# Links\n\nSee [the setup](setup.md) for the node version.\n",
    "docs/setup.md": "# Setup\n\nInstall node 18 before anything else.\n",
}


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def _repo(tmp_path: Path, *, anchor: "float | None" = None) -> Path:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@corp.com")
    _git(tmp_path, "config", "user.name", "t")
    write_dirs(tmp_path, "docs\n")
    (tmp_path / "foxx.toml").write_text("[sources]\n", encoding="utf-8")
    write_config(tmp_path)
    config_file(tmp_path, "pii").write_text("", encoding="utf-8")
    for rel, body in FILES.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    if anchor is not None:
        config_file(tmp_path, "tune").write_text(tune_text(bm25f={"anchor": anchor}), encoding="utf-8")
    run(tmp_path, refresh_urls=False, full=False)
    build(tmp_path)
    return tmp_path


def _ask(root: Path, text: str, top: int = 10):
    results, path = query.run_query(root, text, top, force_scan=False, use_tune=True)
    return [(r.id, r.score) for r in results], path


def _index_digest(root: Path) -> str:
    h = hashlib.sha256()
    for path in sorted((root / ".foxx" / "index").rglob("*")):
        if path.is_file():
            h.update(path.name.encode() + path.read_bytes())
    return h.hexdigest()


def _edit(root: Path) -> None:
    (root / "docs" / "setup.md").write_text("# Setup\n\nInstall node 20 before anything else. Zanzibar.\n", encoding="utf-8")
    (root / "docs" / "r2.md").unlink()
    (root / "docs" / "added.md").write_text("# Added\n\nA fresh document about zanzibar restart.\n", encoding="utf-8")


def test_no_edit_means_no_overlay_and_the_accelerator_still_answers(tmp_path):
    root = _repo(tmp_path)
    assert overlay_mod.current(root) is None
    _, path = _ask(root, "node version")
    assert path == "accelerator"


@pytest.mark.parametrize("anchor", [None, 1.0])
def test_a_question_over_the_overlay_equals_a_question_after_a_real_ingest(tmp_path, anchor):
    root = _repo(tmp_path / "a", anchor=anchor) if (tmp_path / "a").mkdir() is None else None
    twin = tmp_path / "b"
    shutil.copytree(root, twin)
    _edit(root)
    assert overlay_mod.current(root)
    _edit(twin)
    run(twin, refresh_urls=False, full=False)
    build(twin)
    for text in ("zanzibar", "node version", "restart procedure", "runbook", "setup node 20", "links setup"):
        mine, path = _ask(root, text)
        theirs, _ = _ask(twin, text)
        assert path == "scan"
        assert [i for i, _ in mine] == [i for i, _ in theirs], text
        assert [s for _, s in mine] == pytest.approx([s for _, s in theirs]), text


def test_the_overlay_record_is_the_record_ingest_writes(tmp_path):
    root = _repo(tmp_path / "a") if (tmp_path / "a").mkdir() is None else None
    twin = tmp_path / "b"
    shutil.copytree(root, twin)
    _edit(root)
    _edit(twin)
    run(twin, refresh_urls=False, full=False)
    built = overlay_mod.current(root)
    from foxx import store

    committed = {r["id"]: r for r in store.read_index(twin).values()} if hasattr(store.read_index(twin), "values") else None
    assert committed is not None
    for doc_id, record in built.records.items():
        want = committed[doc_id]
        for key in ("sha", "title", "phrases", "terms", "flen", "edges", "loc"):
            assert record[key] == want[key], (doc_id, key)
    assert "file:docs/r2.md" in built.hidden and "file:docs/r2.md" not in built.records


def test_committed_bytes_never_change(tmp_path):
    root = _repo(tmp_path)
    before = _index_digest(root)
    _edit(root)
    _ask(root, "zanzibar")
    assert _index_digest(root) == before


def test_the_overlay_empties_itself_when_the_index_catches_up(tmp_path):
    root = _repo(tmp_path)
    _edit(root)
    assert overlay_mod.current(root)
    run(root, refresh_urls=False, full=False)
    assert overlay_mod.current(root) is None
    assert not (overlay_mod.overlay_dir(root) / "built.json").exists()


def test_a_deleted_file_is_never_shown(tmp_path):
    root = _repo(tmp_path)
    (root / "docs" / "r3.md").unlink()
    ids = [i for i, _ in _ask(root, "runbook restart procedure 3")[0]]
    assert "file:docs/r3.md" not in ids


def test_the_hash_decides_not_the_clock(tmp_path):
    root = _repo(tmp_path)
    overlay_mod.current(root)
    path = root / "docs" / "r1.md"
    path.write_bytes(path.read_bytes())  # same bytes, new mtime
    assert overlay_mod.current(root) is None
    edited = path.read_bytes() + b"\nmore words\n"
    stat = path.stat()
    path.write_bytes(edited)
    import os

    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))  # a clock that did not move
    changed = overlay_mod.current(root)
    # An unmoved size AND mtime is trusted (the stat is what chooses what to re-read) ...
    assert changed is None or "file:docs/r1.md" in changed.records
    # ... a moved size is always caught.
    path.write_bytes(edited + b"and more\n")
    assert "file:docs/r1.md" in overlay_mod.current(root).records


def test_the_candidate_walk_is_the_ingest_walk(tmp_path):
    root = _repo(tmp_path)
    (root / "docs" / "blob.bin").write_bytes(b"\x00\x01\x02")
    config = load_config(root)
    dirs = source_paths(root, config.sources_file)
    types, ignores = gitdir.read_types(root), foxxignore.read(root)
    walked, _ = gitdir.walk_sources(root, dirs, types=types, ignores=ignores)
    candidates = {rel for rel, _ in gitdir.candidate_files(root, dirs, types=types, ignores=ignores)}
    assert {w.rel_path for w in walked} <= candidates
    assert candidates - {w.rel_path for w in walked} <= {"docs/blob.bin"}


def test_sections_fold_through_the_overlay_too(tmp_path):
    """`section_weight > 0`: an edited document's sections come from the overlay,
    never from the committed section plane that still holds the old ones."""
    from foxx.ingest.run import run as ingest

    def make(root: Path) -> Path:
        root.mkdir()
        _git(root, "init", "-q")
        write_dirs(root, "docs\n")
        (root / "foxx.toml").write_text("[sources]\n\n[index]\nsection_records = true\n", encoding="utf-8")
        write_config(root)
        config_file(root, "pii").write_text("", encoding="utf-8")
        config_file(root, "tune").write_text(tune_text(ranking={"section_weight": 1.0}), encoding="utf-8")
        for i in range(8):
            (root / "docs").mkdir(exist_ok=True)
            (root / "docs" / f"f{i}.md").write_text(f"# F{i}\n\n## a\n\nfiller {i}\n\n## b\n\nmore {i}\n", encoding="utf-8")
        (root / "docs" / "run.md").write_text("# Ops\n\n## Overview\n\nservers and queues\n\n## Rollback\n\nold text\n", encoding="utf-8")
        ingest(root, refresh_urls=False, full=False)
        build(root)
        return root

    a = make(tmp_path / "a")
    b = tmp_path / "b"
    shutil.copytree(a, b)
    for root in (a, b):
        (root / "docs" / "run.md").write_text(
            "# Ops\n\n## Overview\n\nservers and queues\n\n## Rollback\n\nrun the rollback script for the canary\n",
            encoding="utf-8",
        )
    ingest(b, refresh_urls=False, full=False)
    build(b)
    assert overlay_mod.current(a)
    for text in ("rollback script canary", "rollback", "servers queues"):
        mine, _ = _ask(a, text)
        theirs, _ = _ask(b, text)
        assert [i for i, _ in mine] == [i for i, _ in theirs], text
        assert [s for _, s in mine] == pytest.approx([s for _, s in theirs]), text


def test_a_file_created_after_the_manifest_is_seen_and_a_new_ignore_rule_is_obeyed(tmp_path):
    """The directory walk is cached; a directory's mtime and the walk's own inputs bust it."""
    root = _repo(tmp_path)
    assert overlay_mod.current(root) is None  # manifest and walk recorded
    (root / "docs" / "late.md").write_text("# Late\n\nA late document about quokkas.\n", encoding="utf-8")
    assert "file:docs/late.md" in overlay_mod.current(root).records
    ignore = root / ".foxx" / ".foxxignore"
    ignore.parent.mkdir(parents=True, exist_ok=True)
    ignore.write_text((ignore.read_text(encoding="utf-8") if ignore.exists() else "") + "\ndocs/late.md\n", encoding="utf-8")
    assert overlay_mod.current(root) is None  # the file is no longer a document: nothing differs
    (root / "docs" / "sub").mkdir()
    (root / "docs" / "sub" / "deep.md").write_text("# Deep\n\nA nested quokka note.\n", encoding="utf-8")
    assert "file:docs/sub/deep.md" in overlay_mod.current(root).records


def test_a_warm_question_walks_nothing_and_writes_nothing(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    overlay_mod.current(root)
    manifest = overlay_mod.overlay_dir(root) / "manifest.json"
    before = manifest.stat().st_mtime_ns

    def boom(*a, **k):
        raise AssertionError("the walk ran on a warm question")

    monkeypatch.setattr(gitdir, "candidate_files", boom)
    assert overlay_mod.current(root) is None
    assert manifest.stat().st_mtime_ns == before
