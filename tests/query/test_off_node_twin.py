"""W-306 — the Node reader hides exactly what the Python reader hides.

Same corpus, same `.foxx/sources.yaml`, same git identity, both readers: the
parsed results must agree on membership, order and `round(9)` scores — with a
plain rule, `for`, `unless`, a link-bearing corpus (anchor text from an off
source goes silent) and the graph verb (an off document is not a node).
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
from l12_fixtures import sources_path

import test_off as base
from foxx import off as off_mod

ENGINE = Path(__file__).resolve().parents[2]
NODE_ENTRY = ENGINE / "node" / "foxx.mjs"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH on this machine")


@pytest.fixture(autouse=True)
def _forget():
    off_mod.forget()
    yield
    off_mod.forget()


def _run(argv: list[str], root: Path, *, node: bool) -> dict:
    if node:
        cmd = ["node", str(NODE_ENTRY), *argv]
        env = os.environ
    else:
        cmd = [sys.executable, "-m", "foxx", *argv]
        env = dict(os.environ, PYTHONPATH=str(ENGINE / "src"))
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=root, env=env)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def _ask(root: Path, q: str, *, node: bool) -> list[tuple]:
    out = _run(["ask", q, "--json", "--top", "20"], root, node=node)
    return [(r["id"], r["loc"], round(r["score"], 9)) for r in out["results"]]


def _with_off(tmp_path: Path, items: str, **kw) -> Path:
    root = base._repo(tmp_path, **kw)
    path = sources_path(root)
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n  off:\n" + items, encoding="utf-8")
    return root


MATRIX = {
    "plain": "    - docs/secret.md\n    - docs/r1.md\n",
    "for": "    - path: docs/r2.md\n      for:\n        - '*@corp.com'\n",
    "unless": "    - path: docs/r3.md\n      unless:\n        - '*@corp.com'\n",
    "mixed": (
        "    - docs/secret.md\n    - path: docs/r2.md\n      for:\n        - '*@CORP.com'\n"
        "    - path: docs/r3.md\n      unless:\n        - '*@elsewhere.org'\n"
    ),
}


@pytest.mark.parametrize("name", sorted(MATRIX))
@pytest.mark.parametrize("email", ["me@corp.com", "x@elsewhere.org"])
def test_both_readers_hide_the_same_documents(tmp_path, name, email):
    root = _with_off(tmp_path, MATRIX[name], email=email)
    py = _ask(root, base.QUESTION, node=False)
    nd = _ask(root, base.QUESTION, node=True)
    assert nd == py
    corp = email.endswith("@corp.com")
    hidden = {
        "plain": {"secret", "r1"},
        "for": {"r2"} if corp else set(),
        "unless": set() if corp else {"r3"},
        "mixed": {"secret", "r2", "r3"} if corp else {"secret"},
    }[name]
    shown = {loc for _, loc, _ in py}
    assert shown.isdisjoint({f"docs/{n}.md" for n in hidden}), f"{name}/{email}: an off document was shown"
    assert shown >= {f"docs/{n}.md" for n in ("r1", "r2", "r3", "r4", "r5", "r6", "secret")} - {f"docs/{n}.md" for n in hidden}, (
        "everything that is not off must still be returned"
    )


def test_no_git_email_fails_closed_in_both_readers(tmp_path):
    root = _with_off(tmp_path, MATRIX["mixed"], email=None)
    env_home = tmp_path / "empty-home"
    env_home.mkdir()
    # The two readers must agree even with no identity: run both with an empty HOME.
    old = os.environ.get("HOME")
    os.environ["HOME"] = str(env_home)
    try:
        py = _ask(root, base.QUESTION, node=False)
        nd = _ask(root, base.QUESTION, node=True)
    finally:
        if old is None:
            del os.environ["HOME"]
        else:
            os.environ["HOME"] = old
    assert nd == py


def test_links_from_an_off_document_go_silent_in_both_readers(tmp_path):
    root = _with_off(tmp_path, "    - docs/linker.md\n", files=base.LINKED)
    py = _ask(root, "zarquon", node=False)
    nd = _ask(root, "zarquon", node=True)
    assert nd == py
    assert "docs/target.md" not in {loc for _, loc, _ in py}


def test_the_graph_has_no_node_for_an_off_document_in_both_readers(tmp_path):
    root = _with_off(tmp_path, "    - docs/b.md\n", files=base._edges_corpus())
    base.build(root)
    py = _run(["explain", "docs/a.md", "--json"], root, node=False)
    nd = _run(["explain", "docs/a.md", "--json"], root, node=True)
    assert nd == py
    assert "docs/b.md" not in json.dumps(py)
