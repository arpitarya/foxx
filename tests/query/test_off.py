"""W-306 / SR-LAW-15 — a document turned off is indexed and never shown.

What this file holds the build to, in the order of the work item's definition
of done: the rule grammar and its writer; the asker's email (read once, memory
only, re-read when git's config moves); the one scorer an off document leaves by
(and nobody else's score moving); the accelerator's `theta` trap; links going
silent; pins losing to off; and every surface that shows a document.
"""

from __future__ import annotations

import dataclasses
import os
import subprocess
from pathlib import Path

import pytest
from l12_fixtures import config_file, scoring, sources_path, write_config, write_dirs

from foxx import query
from foxx.acquire import sourcesfile as sf
from foxx.derive import accel, build
from foxx.ingest.run import run
from foxx import off as off_mod
from foxx.query import scan
from foxx.query.rank import Weighting
from foxx.store import term_hash, write_index

EMAIL = "me@corp.com"


@pytest.fixture(autouse=True)
def _forget_the_email():
    off_mod.forget()
    yield
    off_mod.forget()


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def _repo(tmp_path: Path, off_yaml: str = "", *, email: "str | None" = EMAIL, files: "dict | None" = None,
          anchor: "float | None" = None) -> Path:
    """A real repository: git identity, docs, an ingest and a build."""
    _git(tmp_path, "init", "-q")
    if email is not None:
        _git(tmp_path, "config", "user.email", email)
    _git(tmp_path, "config", "user.name", "t")
    write_dirs(tmp_path, "docs\n")
    (tmp_path / "foxx.toml").write_text("[sources]\n", encoding="utf-8")
    write_config(tmp_path)
    config_file(tmp_path, "pii").write_text("", encoding="utf-8")
    files = files or {
        **{f"docs/r{i}.md": f"# Runbook {i}\n\nThe deploy runbook explains the restart procedure {i}.\n" for i in range(1, 7)},
        "docs/secret.md": "# Secret\n\nThe deploy runbook restart procedure restart restart.\n",
    }
    for rel, body in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    if anchor is not None:
        from l12_fixtures import tune_text

        config_file(tmp_path, "tune").write_text(tune_text(bm25f={"anchor": anchor}), encoding="utf-8")
    if off_yaml:
        path = sources_path(tmp_path)
        path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n" + off_yaml, encoding="utf-8")
    run(tmp_path, refresh_urls=False, full=False)
    build(tmp_path)
    return tmp_path


def _ask(root: Path, q: str, top: int = 10, *, scan_only: bool = False):
    return query.run_query(root, q, top, force_scan=scan_only, use_tune=True)


def _ids(results) -> list[str]:
    return [r.id for r in results]


# -- the grammar, and the writer ----------------------------------------------


GRAMMAR = (
    "paths:\n  include:\n    - docs\n  off:\n    - docs/a.md\n"
    "    - path: docs/b\n      for:\n        - '*@contractor.com'\n"
    "    - path: docs/c\n      unless:\n        - '*@corp.com'\n        - boss@x.org\n"
)


def test_the_off_list_parses_and_a_path_in_it_is_still_indexed():
    parsed = sf.parse(GRAMMAR, origin="t")
    assert [(r.value, r.mode, r.patterns) for r in parsed.off] == [
        ("docs/a.md", "all", ()),
        ("docs/b", "for", ("*@contractor.com",)),
        ("docs/c", "unless", ("*@corp.com", "boss@x.org")),
    ]
    assert {e.value for e in parsed.paths} == {"docs", "docs/a.md", "docs/b", "docs/c"}


@pytest.mark.parametrize("text, why", [
    ("paths:\n  off:\n    - path: d\n      when: x\n", "unknown key"),
    ("paths:\n  off:\n    - for:\n        - '*@a'\n", "no `path:`"),
    ("paths:\n  off:\n    - path: d\n      for:\n        - a\n      unless:\n        - b\n", "both"),
    ("paths:\n  off:\n    - path: d\n      for:\n", "non-empty list"),
    ("paths:\n  off:\n    - d\n    - d\n", "twice"),
])
def test_the_bad_shapes_are_refused_with_their_line(text, why):
    from foxx.errors import FoxxError

    with pytest.raises(FoxxError, match=r"^t:\d+: ") as err:
        sf.parse(text, origin="t")
    assert why in str(err.value)


def test_the_writer_round_trips_every_shape_and_re_adding_a_path_keeps_its_rule():
    text = "paths:\n  include:\n    - docs\n"
    text, a1 = sf.set_off(text, "docs/a.md", "all", (), origin="t")
    text, a2 = sf.set_off(text, "docs/b", "for", ("*@x.com",), origin="t")
    text, a3 = sf.set_off(text, "docs/c", "unless", ("*@y.com", "z@y.com"), origin="t")
    assert (a1, a2, a3) == ("added", "added", "added")
    assert sf.set_off(text, "docs/b", "for", ("*@x.com",), origin="t")[1] == "unchanged"
    assert sf.set_off(text, "docs/b", "all", (), origin="t")[1] == "updated"
    assert [r.value for r in sf.parse(text, origin="t").off] == ["docs/a.md", "docs/b", "docs/c"]
    # `foxx add docs/a.md` (no flags) must not drop the rule that makes it off.
    again, action = sf.set_path(text, "docs/a.md", {}, origin="t")
    assert action == "unchanged" and again == text
    for value in ("docs/c", "docs/a.md", "docs/b"):
        text, _ = sf.remove(text, value, kind="paths", origin="t")
        sf.parse(text, origin="t")  # still a file the reader accepts
    assert sf.parse(text, origin="t").off == ()


def test_a_url_is_turned_off_on_its_own_entry():
    text = "urls:\n  - url: https://w/x\n    fetch: cdp\n    decoder: html\n"
    text, action = sf.set_off(text, "https://w/x", "for", ("*@c.com",), origin="t", url=True)
    assert action == "added"
    rule = sf.parse(text, origin="t").off[0]
    assert (rule.value, rule.mode, rule.patterns, rule.url) == ("https://w/x", "for", ("*@c.com",), True)
    text, _ = sf.set_off(text, "https://w/x", "all", (), origin="t", url=True)
    assert "off_for" not in text and "off: true" in text


# -- who is asking ------------------------------------------------------------


def test_the_condition_matrix_for_unless_and_no_email():
    rules = sf.parse(GRAMMAR, origin="t").off
    cases = {
        "x@contractor.com": {"docs/a.md", "docs/b", "docs/c"},   # for matches; unless does not
        "x@CORP.com": {"docs/a.md"},                              # case-insensitive; unless satisfied
        "boss@x.org": {"docs/a.md"},
        "stranger@z.com": {"docs/a.md", "docs/c"},                # unless unmet -> off
        None: {"docs/a.md", "docs/c"},                            # no email fails closed (decision 6)
    }
    for email, expected in cases.items():
        assert set(off_mod.resolve(rules, email.lower() if email else None).paths) == expected, email


def test_a_directory_rule_covers_what_is_under_it_at_a_slash_boundary():
    hidden = off_mod.resolve(sf.parse("paths:\n  off:\n    - docs/old\n", origin="t").off, None)
    assert hidden.is_off("docs/old") and hidden.is_off("docs/old/a/b.md")
    assert not hidden.is_off("docs/older.md") and not hidden.is_off("docs")


def test_the_email_is_read_once_and_held_in_memory_only(tmp_path, monkeypatch):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "One@Corp.com")
    # A GIT_CONFIG* variable turns the cache off by design (asker_email); a host
    # that sets one (a cloud container does) must not decide this test.
    for name in [n for n in os.environ if n.startswith(off_mod._ENV)]:
        monkeypatch.delenv(name)
    calls = []
    real = off_mod._read_git
    monkeypatch.setattr(off_mod, "_read_git", lambda root: (calls.append(root), real(root))[1])
    assert [off_mod.asker_email(tmp_path) for _ in range(5)] == ["one@corp.com"] * 5
    assert len(calls) == 1
    # Nothing about it reached the disk.
    assert not any("one@corp.com" in p.read_text(errors="ignore") for p in tmp_path.rglob("*")
                   if p.is_file() and ".git" not in p.parts)


def test_a_running_server_sees_a_changed_email_on_its_next_question(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "a@corp.com")
    assert off_mod.asker_email(tmp_path) == "a@corp.com"
    _git(tmp_path, "config", "user.email", "b@elsewhere.org")
    assert off_mod.asker_email(tmp_path) == "b@elsewhere.org"


def test_nothing_is_cached_while_a_git_config_variable_is_set(tmp_path, monkeypatch):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "a@corp.com")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "0")
    calls = []
    real = off_mod._read_git
    monkeypatch.setattr(off_mod, "_read_git", lambda root: (calls.append(1), real(root))[1])
    off_mod.asker_email(tmp_path)
    off_mod.asker_email(tmp_path)
    assert len(calls) == 2


def test_a_repository_with_no_rule_never_reaches_git(tmp_path, monkeypatch):
    def boom(root):  # pragma: no cover - must not be called
        raise AssertionError("git was run for a repository with no off rule")

    monkeypatch.setattr(off_mod, "_read_git", boom)
    assert off_mod.for_root(tmp_path, ()) is off_mod.EMPTY
    # ... nor does a plain rule: it needs no email.
    plain = sf.parse("paths:\n  off:\n    - docs/a.md\n", origin="t").off
    assert off_mod.for_root(tmp_path, plain).is_off("docs/a.md")


# -- the one scorer ------------------------------------------------------------


def _with_off(tmp_path, items: str, **kw) -> Path:
    root = _repo(tmp_path, **kw)
    path = sources_path(root)
    text = path.read_text(encoding="utf-8").rstrip("\n")
    path.write_text(text + "\n  off:\n" + items, encoding="utf-8")
    return root


QUESTION = "deploy runbook restart procedure"


def test_off_documents_leave_the_ranking_and_nobody_elses_score_moves(tmp_path):
    root = _with_off(tmp_path, "    - docs/secret.md\n    - docs/r1.md\n")
    before = {r.id: r.score for r in _ask(_with_off_none(tmp_path / "plain"), QUESTION, 20)[0]}
    got, _ = _ask(root, QUESTION, 20)
    assert "file:docs/secret.md" not in _ids(got) and "file:docs/r1.md" not in _ids(got)
    assert len(got) == 5, "the next documents move up: ten asked for, every other one returned"
    # Statistics keep counting the off documents, so every other score is byte-identical.
    assert {r.id: r.score for r in got} == {i: s for i, s in before.items() if i in _ids(got)}


def _with_off_none(path: Path) -> Path:
    path.mkdir()
    return _repo(path)


@pytest.mark.parametrize("top", [1, 5, 10, 20])
def test_the_scan_and_the_accelerator_agree_with_off_documents_crowding_the_top(tmp_path, top):
    """The `_kth_score` trap: an off document must not raise `theta`.

    Anchor text is off here so the accelerator may answer (`run_query` falls back
    to the scan while an off document and a live anchor field meet)."""
    docs = []
    for i in range(80):
        strong = i % 4 == 0           # the true top is all off
        docs.append({
            "id": f"file:d{i:03d}.md", "src": "git", "loc": f"d{i:03d}.md", "mode": "extracted",
            "title": f"D{i}", "phrases": [], "edges": [],
            "terms": {term_hash("alpha"): [9 if strong else 2, 1], term_hash(f"filler{i}"): [1, 0]},
            "flen": [30 if strong else 90],
        })
    write_index(tmp_path, docs)
    write_config(tmp_path)
    build(tmp_path)
    hidden = off_mod.Resolved(None, frozenset(f"d{i:03d}.md" for i in range(80) if i % 4 == 0))
    weighting = Weighting(off=hidden)
    expected = [(r.id, round(r.score, 9)) for r in scan.ask(tmp_path, "alpha", top=top, weighting=weighting, scoring=scoring())]
    assert len(expected) == min(top, 60) and not any(int(i[6:9]) % 4 == 0 for i, _ in expected)
    for skipping in (False, True):
        got = accel.ask(tmp_path, "alpha", top=top, skipping=skipping, weighting=weighting, scoring=scoring())
        assert [(r.id, round(r.score, 9)) for r in got] == expected, f"top={top} skipping={skipping}"


def test_with_no_off_list_the_weighting_is_the_one_that_shipped():
    assert Weighting().trivial and not Weighting().off
    assert not Weighting(off=off_mod.Resolved(None, frozenset({"a"}))).trivial


# -- the per-asker rules, end to end -------------------------------------------


def test_for_and_unless_follow_the_asker_through_a_real_git_repo(tmp_path):
    items = (
        "    - path: docs/r2.md\n      for:\n        - '*@corp.com'\n"
        "    - path: docs/r3.md\n      unless:\n        - '*@corp.com'\n"
    )
    root = _with_off(tmp_path, items)
    got = _ids(_ask(root, QUESTION, 20)[0])
    assert "file:docs/r2.md" not in got and "file:docs/r3.md" in got      # the asker is @corp.com
    off_mod.forget()
    _git(root, "config", "user.email", "x@elsewhere.org")
    got = _ids(_ask(root, QUESTION, 20)[0])
    assert "file:docs/r2.md" in got and "file:docs/r3.md" not in got


def test_no_git_email_fails_closed(tmp_path, monkeypatch):
    items = (
        "    - path: docs/r2.md\n      for:\n        - '*@corp.com'\n"
        "    - path: docs/r3.md\n      unless:\n        - '*@corp.com'\n"
        "    - docs/r4.md\n"
    )
    root = _with_off(tmp_path, items)
    monkeypatch.setattr(off_mod, "asker_email", lambda _root: None)
    got = _ids(_ask(root, QUESTION, 20)[0])
    assert "file:docs/r2.md" in got                     # `for` does not match
    assert "file:docs/r3.md" not in got                 # `unless` does
    assert "file:docs/r4.md" not in got                 # plain off is unaffected


def test_turning_a_document_off_needs_no_reingest(tmp_path):
    root = _repo(tmp_path)
    assert "file:docs/secret.md" in _ids(_ask(root, QUESTION, 20)[0])
    shards = {p: p.read_bytes() for p in sorted((root / ".foxx" / "index").rglob("*")) if p.is_file()}
    path = sources_path(root)
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n  off:\n    - docs/secret.md\n", encoding="utf-8")
    assert "file:docs/secret.md" not in _ids(_ask(root, QUESTION, 20)[0])
    assert shards == {p: p.read_bytes() for p in sorted((root / ".foxx" / "index").rglob("*")) if p.is_file()}


# -- links go silent -----------------------------------------------------------


LINKED = {
    "docs/target.md": "# Widget\n\nthis page explains the widget machinery in detail\n",
    "docs/linker.md": "# Linker\n\nSee [the zarquon protocol](target.md) for details.\n",
    "docs/other.md": "# Other\n\nan unrelated page about machinery and details\n",
    **{f"docs/filler-{i:02d}.md": f"# Filler {i}\n\nfiller body text number {i}\n" for i in range(12)},
}


def test_an_off_documents_links_go_silent_and_the_scan_answers(tmp_path):
    root = _repo(tmp_path, files=LINKED)
    got, path = _ask(root, "zarquon", 5)
    assert "file:docs/target.md" in _ids(got), "the fixture must reach the target through its linker's words"
    assert path == "accelerator"
    path_ = sources_path(root)
    path_.write_text(path_.read_text(encoding="utf-8").rstrip("\n") + "\n  off:\n    - docs/linker.md\n", encoding="utf-8")
    got, path = _ask(root, "zarquon", 5)
    assert "file:docs/target.md" not in _ids(got), "the anchor text came only from the off linker"
    assert path == "scan", "the accelerator's anchor plane cannot subtract one source"


# -- pins, the graph, and every surface -----------------------------------------


def test_off_beats_a_pin(tmp_path, monkeypatch):
    root = _with_off(tmp_path, "    - docs/secret.md\n")
    monkeypatch.setattr("foxx.store.corrections.pinned_for", lambda r, q: "file:docs/secret.md")
    got, _ = _ask(root, QUESTION, 10)
    assert "file:docs/secret.md" not in _ids(got)


def _edges_corpus() -> dict:
    return {
        "docs/a.md": "# A\n\nsee [b](b.md) and [c](c.md)\n",
        "docs/b.md": "# B\n\nsee [c](c.md)\n",
        "docs/c.md": "# C\n\nthe end\n",
    }


def test_an_off_document_is_not_a_node_of_the_graph(tmp_path):
    from foxx.graph import plane as plane_mod

    root = _repo(tmp_path, files=_edges_corpus())
    assert "file:docs/b.md" in plane_mod.load(root).graph.nodes
    path = sources_path(root)
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n  off:\n    - docs/b.md\n", encoding="utf-8")
    plane = plane_mod.load(root)
    assert "file:docs/b.md" not in plane.graph.nodes
    assert all("file:docs/b.md" not in (e.src, e.dst) for e in plane.graph.edges)
    assert all(n != "file:docs/b.md" for n in plane.communities)


def test_the_mcp_tools_answer_an_off_document_as_absent(tmp_path):
    from foxx import mcp
    from foxx.errors import FoxxError

    root = _with_off(tmp_path, "    - docs/secret.md\n")
    with pytest.raises(FoxxError, match="not a file in this repository"):
        mcp._passage(root, {"path": "docs/secret.md"})
    assert mcp._passage(root, {"path": "docs/r1.md"})["text"]
    with pytest.raises(FoxxError, match="not in the index"):
        mcp._related(root, {"path": "docs/secret.md"})
    hits = mcp._search(root, {"query": QUESTION}, top=20, max_headings=0)
    assert all("secret" not in str(h) for h in hits["results"])


def test_the_language_server_does_not_know_an_off_document(tmp_path):
    from foxx import lsp

    root = _with_off(tmp_path, "    - docs/secret.md\n")
    server = lsp.Server(root, top=5)
    records = server._records()
    assert "file:docs/secret.md" not in records and "file:docs/r1.md" in records


def test_the_explorer_prunes_an_off_document_from_every_report():
    hidden = off_mod.Resolved(None, frozenset({"docs/secret.md"}))
    payload = {
        "documents": [{"loc": "docs/a.md"}, {"loc": "docs/secret.md", "sha": "x"}],
        "worst": [{"doc": {"id": "file:docs/secret.md", "title": "S"}}, {"doc": {"id": "file:docs/a.md"}}],
        "names": ["docs/secret.md", "docs/a.md"],
    }
    assert off_mod.prune(hidden, payload) == {
        "documents": [{"loc": "docs/a.md"}],
        "worst": [{"doc": {"id": "file:docs/a.md"}}],
        "names": ["docs/a.md"],
    }
    assert off_mod.prune(off_mod.EMPTY, payload) is payload


# -- the receipt and --why name the rule -----------------------------------------


def test_the_receipt_records_the_asker_and_every_rule_that_took_effect(tmp_path):
    from foxx.query import provenance

    root = _with_off(tmp_path, "    - path: docs/secret.md\n      for:\n        - '*@corp.com'\n")
    resolved = off_mod.for_repo(root)
    receipt = provenance.receipt(root, QUESTION, path="index", subject=[], off=resolved)
    got = receipt["predicate"]["inputs"]["off"]
    assert got["email"] == EMAIL
    assert got["rules"] == [["docs/secret.md", "for", ["*@corp.com"]]]
    # ... and a receipt with no rule in effect carries no `off` key at all.
    bare = provenance.receipt(root, QUESTION, path="index", subject=[], off=off_mod.EMPTY)
    assert "off" not in bare["predicate"]["inputs"]


def test_why_names_the_rule_that_turned_a_document_off(tmp_path):
    import json
    import sys

    root = _with_off(tmp_path, "    - docs/secret.md\n")
    out = subprocess.run(
        [sys.executable, "-m", "foxx", "ask", QUESTION, "--why", "--json"],
        cwd=root, capture_output=True, text=True, check=True,
    ).stdout
    payload = json.loads(out)
    assert payload["derivation"]["off"] == {"email": None, "rules": [["docs/secret.md", "all", []]]}
