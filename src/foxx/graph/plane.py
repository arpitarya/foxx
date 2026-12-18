"""`.foxx/runtime/graph.json` — the derived graph plane.

## Why the graph plane is derived and not committed

Edges are already committed, on the records that own them. Communities are
**not**, and that is a decision rather than an omission: a community label is
a global property of the whole edge set, so adding one document can legally
change the label of documents it has no edge to. Committing that means a
one-file commit produces a diff across the corpus — the opposite of what the
committed plane is optimised for.

So the split follows the wire/runtime split the rest of the engine already
uses: **edges are committed because they are local and diffable; communities
are derived because they are global and would not be.** The plane is
gitignored, disposable, and rebuilt by `foxx build` from the committed shards
alone — the same contract the accelerator has.

Edges are copied in alongside the communities so a graph query reads one file
instead of every shard. That is a speed decision with no semantic content:
the committed records remain the source of truth, and a stale plane is
refused rather than trusted.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..errors import FoxxError
from . import community as community_mod
from .model import Edge, Graph, edges_from_records
from ..constants import fixed

__all__ = ["GRAPH_NAME", "SCHEMA", "build_plane", "load", "GraphPlane"]

GRAPH_NAME = fixed("graph", "file")
SCHEMA = fixed("graph", "schema")


class GraphPlane:
    """The loaded plane: a `Graph`, plus the community each node landed in."""

    def __init__(self, graph: Graph, communities: dict[str, str]) -> None:
        self.graph = graph
        self.communities = communities

    def community_of(self, node: str) -> str | None:
        return self.communities.get(node)

    def members(self, label: str) -> list[str]:
        return sorted(n for n, c in self.communities.items() if c == label)


def build_plane(directory: Path, records: list[dict]) -> int:
    """Write the plane. Returns bytes written, matching the build's convention."""
    edges = edges_from_records(records)
    graph = Graph(edges)
    communities = community_mod.assign(graph)

    payload = {
        "schema": SCHEMA,
        # Sorted, and a list of lists rather than a list of objects: this file
        # is machine-written and machine-read, and four values per edge beats
        # four repeated keys per edge at a million of them.
        "edges": [[e.src, e.kind, e.dst, e.grade] for e in graph.edges],
        "communities": {node: communities[node] for node in sorted(communities)},
    }
    text = json.dumps(payload, indent=None, sort_keys=False, separators=(",", ":")) + "\n"
    path = directory / GRAPH_NAME
    # `newline="\n"` disables the platform-default translation write_text()
    # otherwise applies. This file is asserted byte-identical across two
    # builds on two machines (SR-GRAPH); a Windows build would otherwise
    # commit CRLF where a POSIX build commits LF, breaking that assertion
    # on the one axis it is actually checked across.
    path.write_text(text, encoding="utf-8", newline="\n")
    return len(text.encode("utf-8"))


def load(root: Path) -> GraphPlane:
    """Read the plane, or fail with the command that creates it."""
    from ..derive import format as fmt

    path = fmt.runtime_dir(root) / GRAPH_NAME
    if not path.exists():
        raise FoxxError("the graph lane needs the derived plane - run `foxx build` first")

    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema") != SCHEMA:
        raise FoxxError(
            f"{path} has schema {payload.get('schema')!r}, expected {SCHEMA!r} - "
            "run `foxx build` to rebuild the derived plane"
        )

    # 🔴 **STALENESS, which this module's docstring and SR-GRAPH both claimed
    # was checked and which nothing checked** (W-140 row 5, fixed 2026-09-12).
    # The version check above catches a plane from a different foxx; it says
    # nothing about a plane built before the last ingest — so `explain`, `graph`
    # and `path` would answer from edges the committed records no longer have,
    # confidently and with no warning. A graph verb's whole product is a
    # relationship, and a relationship read out of a stale plane is wrong in the
    # one way the reader cannot see.
    #
    # `accel.is_fresh` is reused rather than reimplemented: `foxx build` writes
    # this plane and the accelerator in one pass from the same shards, so the
    # same shard sizes and mtimes invalidate both. A second staleness rule would
    # be a second thing to drift.
    from ..derive import accel

    if not accel.is_fresh(root):
        raise FoxxError(
            f"{path} is stale - the index has changed since `foxx build` wrote it. "
            "Run `foxx build` to rebuild the derived plane"
        )

    # Checked against `schemas/graph.schema.json` before it is trusted. This is
    # the largest derived structure foxx writes and it had NO guard of the
    # DOCS_FIELDS kind -- and unlike the others it is one of
    # DETERMINISTIC_FILES, so a drifted shape breaks a byte-identity assertion
    # that surfaces somewhere other than the change that caused it.
    _schema().validate(payload, label=str(path))
    edges = [Edge(src=s, kind=k, dst=d, grade=g) for s, k, d, g in payload["edges"]]
    communities = dict(payload["communities"])
    # 🔴 W-306 / SR-LAW-15: a document turned off for this asker is not a node,
    # and its edges go silent — it is never a neighbour, never a route, never a
    # community member. Pruned HERE, in the one loader, so `ask`'s related tier,
    # `foxx graph`, `explain`, `path` and `foxx_related` all agree. No off rule:
    # this line costs one `stat`, and the graph is byte-for-byte what it was.
    from .. import off as off_mod

    hidden = off_mod.for_repo(root)
    if hidden:
        gone = {n for n in {*(e.src for e in edges), *(e.dst for e in edges), *communities}
                if hidden.is_off(off_mod.loc_of_id(n))}
        if gone:
            edges = [e for e in edges if e.src not in gone and e.dst not in gone]
            communities = {n: c for n, c in communities.items() if n not in gone}
    return GraphPlane(Graph(edges), communities)


def _schema():
    """The declared shape of `graph.json`, in `schemas/graph.schema.json`."""
    from ..constants import fixed
    from ..schema import load as load_schema

    return load_schema(fixed("schema_files", "graph")).shape("graph_plane")
