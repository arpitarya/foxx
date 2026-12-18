"""The pending lane — what OTHER worktrees have changed, shown beside the answer.

**Owned by [SR-WORKTREES](../../records/0167_worktrees.md)** (W-307 phase 4,
[SR-LAW-16](../../records/0018_LAW-16-a-checkout-answers-for-itself.md)). A
checkout answers for itself; another checkout's work is shown only as *pending*,
in a lane of its own, **never inside the results**. The asking checkout's ranking
is byte-identical with and without the lane (gate G0): the lane runs AFTER the
answer is final and only reads it.

## How an entry is found (measured, W-307 step 4.0)

A pending change is a file in a registered worktree whose bytes differ from the
ASKING checkout's indexed copy — committed on that worktree's branch or not. It
is found by the phase 3 manifest machinery run over the OTHER worktree's files
(`overlay.compute`, a stat manifest under the asking checkout's
`.foxx/runtime/overlay/pending/`), not by git: the filed run
`work/regression/2026-12-17-w307-step-4-0-pending-lane-latency/` measured 23 ms
for six worktrees against 100–234 ms for `git diff`. A file the other worktree
LACKS is not a change it made (a worktree on an older branch lacks files this
one has), so deletions are not entries.

## How an entry is scored

Only a worktree whose changed documents carry a query term is scored at all. It
is scored by asking the question again over *this checkout's view with that
worktree's records laid over it* — the same scan, the same weights — and an entry
is a document of that worktree that lands in the top results there: `rank if
merged`, paired with the result it would replace. Nothing is mixed into the real
list, so the band and the receipt describe the real answer only.

Nothing here holds content: the cache keeps index terms and hashes (L3), the
changed lines are read from the two copies at question time.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path

from . import overlay as overlay_mod
from . import worktrees as worktrees_mod
from .constants import fixed
from .errors import FoxxError

__all__ = ["lane", "render"]


def _cache_dir(root: Path, real: str) -> Path:
    key = hashlib.blake2b(real.encode("utf-8"), digest_size=fixed("overlay", "digest_bytes")).hexdigest()
    return overlay_mod.overlay_dir(root) / fixed("pending", "dir") / key


def _lockmaster(root: Path) -> dict:
    """`{real worktree path: (item, status)}` from lockmaster's change files — optional, read-only."""
    try:
        directory = worktrees_mod.common_dir(root) / fixed("pending", "lockmaster_dir")
    except FoxxError:
        return {}
    found: dict[str, tuple[float, str, str]] = {}
    for path in sorted(directory.glob(fixed("pending", "lockmaster_glob"))) if directory.is_dir() else ():
        try:
            data = json.loads(path.read_bytes())
            where, item, status = os.path.realpath(data["worktree"]), data["item"], data["status"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        stamp = data.get("updated") or 0
        if where not in found or stamp >= found[where][0]:
            found[where] = (stamp, item, status)
    return {where: (item, status) for where, (_, item, status) in found.items()}


def _remember(root: Path, directory: Path, w) -> None:
    """Who a cache is for, so the Node reader — which has no register — can read it (best effort)."""
    overlay_mod._write_json(directory / fixed("pending", "who"), {
        "root": w.real, "name": os.path.basename(w.real), "branch": w.branch,
        "label": fixed("pending", "label_main") if _is_main(root, w.real) else fixed("pending", "label_pending"),
        "lockmaster": str(worktrees_mod.common_dir(root) / fixed("pending", "lockmaster_dir")),
    })


def _forget(root: Path, keep: set) -> None:
    """Drop the caches of checkouts that are no longer registered: a stale cache must not outlive its worktree."""
    base = overlay_mod.overlay_dir(root) / fixed("pending", "dir")
    for child in base.iterdir() if base.is_dir() else ():
        if child.name not in keep:
            shutil.rmtree(child, ignore_errors=True)


def _others(root: Path) -> list:
    """The usable registered checkouts that are not `root` itself."""
    try:
        rows = worktrees_mod.list_all(root)
    except FoxxError:
        return []
    me = os.path.realpath(root)
    return [w for w in rows if w.state == fixed("worktrees", "state_ok") and w.real != me]


def _is_main(root: Path, real: str) -> bool:
    try:
        common = worktrees_mod.common_dir(root)
    except FoxxError:
        return False
    return common.name == fixed("checkouts", "git_entry") and os.path.realpath(common.parent) == real


def _change(root: Path, other: Path, loc: str, query: str) -> list[str]:
    """The lines `other`'s copy of `loc` lacks (`-`) and adds (`+`) against this checkout's — those naming a query word first.

    A multiset difference, not a positional diff: the same lines in a different
    order are not a change, and the rule is one both readers state in a line.
    """
    pattern = re.compile(fixed("pending", "word_pattern"))
    words = {w for w in pattern.findall(query.lower()) if len(w) >= fixed("pending", "min_word")}
    try:
        theirs = (other / loc).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    mine_path = root / loc
    if not mine_path.is_file():
        return [fixed("pending", "new_doc")]
    mine = mine_path.read_text(encoding="utf-8", errors="replace").splitlines()
    mine_count, theirs_count = Counter(mine), Counter(theirs)
    changed = []
    for sign, lines, other_side in (("-", mine, theirs_count), ("+", theirs, mine_count)):
        budget = Counter(other_side)
        for line in lines:
            if budget[line] > 0:
                budget[line] -= 1
            else:
                changed.append(sign + line)
    hits = [line for line in changed if words & set(pattern.findall(line.lower()))]
    width = fixed("pending", "max_line_width")
    return [line[:width] for line in (hits or changed)[: fixed("pending", "max_change_lines")]]


def lane(root: Path, query: str, results: list, *, top: int, tune, expand: str, scope) -> list[dict]:
    """The pending entries for a question already answered as `results` — `[]` when there are none."""
    from .query import run_query
    from .query.scan import query_term_hashes
    from .text import identifiers as ids_mod

    others = _others(root)
    if not others:
        return []
    ids = ids_mod.for_root(root)
    wanted = set(query_term_hashes(query, ids))
    base = overlay_mod.recalled(root)
    prefix = fixed("overlay", "file_prefix")
    managed = _lockmaster(root)
    real_rank = {r.id: n for n, r in enumerate(results, 1)}

    changed: dict[str, tuple] = {}  # real path -> (worktree, overlay)
    for w in others:
        directory = _cache_dir(root, w.real)
        ov = overlay_mod.compute(Path(w.real), base=root, directory=directory, deletions=False)
        if ov:
            changed[w.real] = (w, ov)
            _remember(root, directory, w)
    _forget(root, {_cache_dir(root, w.real).name for w in others})

    # Which worktrees changed which file, to what: a document two of them changed differently clashes.
    shas: dict[str, dict[str, str]] = {}
    for real, (w, ov) in changed.items():
        for doc_id, record in ov.records.items():
            shas.setdefault(doc_id, {})[real] = record["sha"]

    entries: list[dict] = []
    for real, (w, ov) in changed.items():
        if not any(wanted & set(record["terms"]) for record in ov.records.values()):
            continue  # nothing it changed carries a query word: not scored at all
        view = base.merged(ov) if base else ov
        merged, _ = run_query(
            root, query, top, force_scan=True, tune=tune, use_tune=True, expand=expand, scope=scope,
            overlay_override=view,
        )
        for n, hit in enumerate(merged, 1):
            if hit.id not in ov.records:
                continue
            record = ov.records[hit.id]
            clash = sorted(
                os.path.basename(other) for other, sha in shas[hit.id].items() if other != real and sha != record["sha"]
            )
            item, status = managed.get(real, (None, None))
            replaced = real_rank.get(hit.id)
            entries.append({
                "doc": hit.id,
                "loc": record["loc"],
                "title": record.get("title") or hit.title,
                "label": fixed("pending", "label_main") if _is_main(root, real) else fixed("pending", "label_pending"),
                "worktree": os.path.basename(real),
                "branch": w.branch,
                "item": item,
                "status": status,
                "rank_if_merged": n,
                "replaces": (
                    {"rank": replaced, "title": results[replaced - 1].title} if replaced is not None else None
                ),
                "clash": clash,
                "change": _change(root, Path(real), record["loc"], query),
            })
    entries.sort(key=lambda e: (e["rank_if_merged"], e["worktree"], e["doc"]))
    return entries[: fixed("pending", "max_entries")]


def render(entries: list[dict]) -> list[str]:
    """The lane as text lines — empty when there is nothing pending."""
    if not entries:
        return []
    marker = fixed("pending", "marker")
    out = ["", fixed("pending", "heading")]
    for e in entries:
        replaces = (
            fixed("pending", "replaces_fmt").format(rank=e["replaces"]["rank"], title=e["replaces"]["title"])
            if e["replaces"] else fixed("pending", "new_fmt")
        )
        item = fixed("pending", "item_fmt").format(item=e["item"], status=e["status"]) if e["item"] else ""
        clash = fixed("pending", "clash_fmt").format(names=", ".join(e["clash"])) if e["clash"] else ""
        template = fixed("pending", "line_main") if e["label"] == fixed("pending", "label_main") else fixed("pending", "line_pending")
        out.append("  " + template.format(
            marker=marker, title=e["title"], loc=e["loc"], label=e["label"], worktree=e["worktree"],
            item=item, rank=e["rank_if_merged"], replaces=replaces, clash=clash,
        ))
        out.extend(fixed("pending", "change_fmt").format(line=line) for line in e["change"])
    return out
