"""W-307 phase 3 — the Node reader folds the same overlay Python built, and says so when it cannot.

Node cannot extract, so it cannot build an overlay: it reads the manifest and the
cache Python last wrote, re-verifies every file they name by stat and hash, and
folds the cached records in through the same scan loop. Two properties are held:

- **with an overlay Python built, both readers answer identically** — same
  documents, same order, same `round(9)` scores — over an edit, a deletion, and
  with the anchor field and the section plane on;
- **with an edit Python has not built a record for, Node answers from the
  committed index and says so on stderr** — it never guesses a record.

Compared on parsed values, never stdout bytes (W-107 hazard H2).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from l12_fixtures import config_file, tune_text

import test_overlay as base
from foxx import overlay as overlay_mod

ENGINE = Path(__file__).resolve().parents[2]
NODE_ENTRY = ENGINE / "node" / "foxx.mjs"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH on this machine")


def _run(argv: list[str], root: Path, *, node: bool):
    if node:
        cmd, env = ["node", str(NODE_ENTRY), *argv], os.environ
    else:
        cmd, env = [sys.executable, "-m", "foxx", *argv], dict(os.environ, PYTHONPATH=str(ENGINE / "src"))
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=root, env=env)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout), proc.stderr


def _ask(root: Path, q: str, *, node: bool):
    out, err = _run(["ask", q, "--json", "--top", "20"], root, node=node)
    return [(r["id"], r["loc"], round(r["score"], 9)) for r in out["results"]], err


QUESTIONS = ("zanzibar", "node version", "restart procedure", "runbook", "links setup")


@pytest.mark.parametrize("anchor", [None, 1.0])
def test_both_readers_answer_the_edited_tree_identically(tmp_path, anchor):
    root = base._repo(tmp_path, anchor=anchor)
    base._edit(root)
    assert overlay_mod.current(root)  # Python builds the overlay (and its cache) here
    for q in QUESTIONS:
        py, _ = _ask(root, q, node=False)
        nd, err = _ask(root, q, node=True)
        assert nd == py, q
        assert "overlay" not in err, err
    assert _ask(root, "zanzibar", node=True)[0], "Node ignored the overlay"


def test_node_never_shows_a_deleted_document_and_never_guesses_an_unbuilt_edit(tmp_path):
    root = base._repo(tmp_path)
    overlay_mod.current(root)  # a manifest exists; no edit yet
    (root / "docs" / "r3.md").unlink()
    py, _ = _ask(root, "runbook restart procedure 3", node=False)  # Python builds the overlay
    nd, err = _ask(root, "runbook restart procedure 3", node=True)
    assert nd == py and "file:docs/r3.md" not in [i for i, _, _ in nd] and "overlay" not in err
    # An edit made after Python last ran: Node cannot build a record for it.
    (root / "docs" / "setup.md").write_text("# Setup\n\nInstall node 22 now. Quokka.\n", encoding="utf-8")
    nd, err = _ask(root, "quokka", node=True)
    assert "not in this checkout's overlay" in err
    assert "file:docs/setup.md" not in [i for i, _, _ in nd]  # the committed copy has no such word
    py, _ = _ask(root, "quokka", node=False)
    assert py and py[0][0] == "file:docs/setup.md"
    nd, err = _ask(root, "quokka", node=True)  # Python has now built it: both agree
    assert nd == py and "overlay" not in err


def test_both_readers_agree_with_sections_on(tmp_path):
    root = tmp_path / "s"
    root.mkdir()
    subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
    from l12_fixtures import write_config, write_dirs
    from foxx.derive import build
    from foxx.ingest.run import run

    write_dirs(root, "docs\n")
    (root / "foxx.toml").write_text("[sources]\n\n[index]\nsection_records = true\n", encoding="utf-8")
    write_config(root)
    config_file(root, "pii").write_text("", encoding="utf-8")
    config_file(root, "tune").write_text(tune_text(ranking={"section_weight": 1.0}), encoding="utf-8")
    (root / "docs").mkdir()
    for i in range(8):
        (root / "docs" / f"f{i}.md").write_text(f"# F{i}\n\n## a\n\nfiller {i}\n\n## b\n\nmore {i}\n", encoding="utf-8")
    (root / "docs" / "run.md").write_text("# Ops\n\n## Overview\n\nservers and queues\n\n## Rollback\n\nold text\n", encoding="utf-8")
    run(root, refresh_urls=False, full=False)
    build(root)
    (root / "docs" / "run.md").write_text(
        "# Ops\n\n## Overview\n\nservers and queues\n\n## Rollback\n\nrun the rollback script for the canary\n", encoding="utf-8"
    )
    assert overlay_mod.current(root)
    for q in ("rollback script canary", "rollback", "servers queues"):
        py, _ = _ask(root, q, node=False)
        nd, err = _ask(root, q, node=True)
        assert nd == py, q
