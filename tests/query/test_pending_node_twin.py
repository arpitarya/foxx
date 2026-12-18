"""W-307 phase 4 — the Node reader shows the same pending lane the Python one did.

Node has no worktree register and cannot build a record: it reads the caches
Python's lane left under `.foxx/runtime/overlay/pending/`, re-verifies them against
this checkout's index, and scores with the same scan. Held here:

- after a Python question, **both readers print the same `pending` entries** for
  the same question — documents, ranks, replaced results, changed lines, clash,
  lockmaster item — in `ask --json` and in `foxx_search`;
- **the real `results` are the same with and without the lane**, on both;
- Node shows nothing for a worktree Python has not seen yet (it never guesses),
  and `--no-pending` removes the lane on both.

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

import test_pending as base

ENGINE = Path(__file__).resolve().parents[2]
NODE_ENTRY = ENGINE / "node" / "foxx.mjs"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH on this machine")


def _run(argv, root: Path, *, node: bool):
    if node:
        cmd, env = ["node", str(NODE_ENTRY), *argv], os.environ
    else:
        cmd, env = [sys.executable, "-m", "foxx", *argv], dict(os.environ, PYTHONPATH=str(ENGINE / "src"))
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=root, env=env)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _ask(root: Path, q: str, *, node: bool, flags=()):
    return json.loads(_run(["ask", q, "--json", "--top", "20", *flags], root, node=node))


def _two_worktrees(tmp_path: Path) -> Path:
    main = base._repo(tmp_path)
    base._setup(base._worktree(main, "wt-a"), "Install node 20 first. Zanzibar.")
    base._setup(base._worktree(main, "wt-b"), "Install node 22 first.")
    changes = main / ".git" / "lockmaster" / "changes"
    changes.mkdir(parents=True)
    (changes / "W-901.json").write_text(
        json.dumps({"item": "W-901", "status": "queued", "worktree": str(main.parent / "wt-a"), "updated": 1}),
        encoding="utf-8",
    )
    return main


def test_both_readers_print_the_same_lane_and_the_same_results(tmp_path):
    main = _two_worktrees(tmp_path)
    py = _ask(main, "node version", node=False)  # Python's question fills the caches Node reads
    assert [e["worktree"] for e in py["pending"]] == ["wt-a", "wt-b"]
    nd = _ask(main, "node version", node=True)
    assert nd["pending"] == py["pending"]
    assert nd["results"] == py["results"] or [
        (r["id"], round(r["score"], 9)) for r in nd["results"]
    ] == [(r["id"], round(r["score"], 9)) for r in py["results"]]
    assert {e["worktree"]: e["clash"] for e in py["pending"]} == {"wt-a": ["wt-b"], "wt-b": ["wt-a"]}
    assert py["pending"][0]["item"] == "W-901"


def test_the_lane_never_moves_the_results_on_either_reader(tmp_path):
    main = _two_worktrees(tmp_path)
    for node in (False, True):
        _ask(main, "node version", node=False)
        with_lane = _ask(main, "node version", node=node)
        without = _ask(main, "node version", node=node, flags=["--no-pending"])
        assert "pending" in with_lane and "pending" not in without
        assert with_lane["results"] == without["results"]


def test_node_shows_nothing_for_a_worktree_python_has_not_seen(tmp_path):
    main = base._repo(tmp_path)
    base._setup(base._worktree(main, "wt-a"))
    assert "pending" not in _ask(main, "node version", node=True)
    assert [e["worktree"] for e in _ask(main, "node version", node=False)["pending"]] == ["wt-a"]
    assert [e["worktree"] for e in _ask(main, "node version", node=True)["pending"]] == ["wt-a"]


def test_the_text_lane_is_the_same_on_both_readers(tmp_path):
    main = _two_worktrees(tmp_path)
    py = _run(["ask", "node version"], main, node=False)
    nd = _run(["ask", "node version"], main, node=True)
    lane = lambda out: out[out.index("  pending in other worktrees"):]  # noqa: E731
    assert lane(nd) == lane(py)
    assert "pending in wt-a (W-901, queued)" in lane(py) and "conflicts with wt-b" in lane(py)


def test_foxx_search_carries_the_same_lane_on_both_readers(tmp_path):
    main = _two_worktrees(tmp_path)
    py_lane = _ask(main, "node version", node=False)["pending"]
    request = (
        '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},'
        '"clientInfo":{"name":"t","version":"0"}}}\n'
        '{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
        '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"foxx_search","arguments":{"query":"node version"}}}\n'
    )
    for node in (False, True):
        cmd = ["node", str(NODE_ENTRY), "mcp"] if node else [sys.executable, "-m", "foxx", "mcp"]
        env = os.environ if node else dict(os.environ, PYTHONPATH=str(ENGINE / "src"))
        proc = subprocess.run(cmd, input=request, capture_output=True, text=True, encoding="utf-8", cwd=main, env=env)
        replies = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        payload = json.loads(next(r for r in replies if r.get("id") == 2)["result"]["content"][0]["text"])
        assert payload["pending"] == py_lane, node
