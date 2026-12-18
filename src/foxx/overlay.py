"""The freshness overlay — a checkout's own edits win in its own questions.

**Owned by [SR-WORKTREES](../../records/0167_worktrees.md)** (W-307 phase 3,
[SR-LAW-16](../../records/0018_LAW-16-a-checkout-answers-for-itself.md)). The
committed index describes the last commit's files; the working tree holds the
copy a person is editing. A question asked from a checkout is answered from
**the edited copy**, never the stale one, and **committed bytes never change**.

## What "changed" means

A file is changed when **its hash differs from the hash its index record holds**
— the very test refer runs after ranking, run before it. The hash decides. The
clock only chooses which files to re-hash: a stat manifest in
`.foxx/runtime/overlay/` holds `(size, mtime_ns, sha)` per file, a file whose
size or mtime moved is re-read, and every other file keeps its recorded hash.
No git command runs at question time, and the answer is a function of the bytes
(L4). The first question in a checkout reads every document once to fill the
manifest; each later one stats them.

## What the overlay is

For each changed or new file, the record a fresh ingest would write — built by
the same calls (`parse_document` → redaction → `extract_fields` → hashing →
edges), with `ver`, `superseded` and `mtime` carried from the committed record.
For each deleted file, nothing. `query/scan.py` reads the committed lines
**minus** the ids the overlay replaces or deletes, **plus** the overlay's own
lines, through the one loop body, so `df`, `n`, the average length and the
anchor totals all fold at read time. While an overlay exists the scan answers
(the accelerator's postings are baked from the committed bytes, and W-306 set
the precedent), so scan, accelerator and Node cannot drift.

**Empty means absent.** With no edit `current` returns `None` and every code
path downstream is the one that ran before this module existed (gate G0).

Nothing here is committed and nothing here holds content: the overlay keeps
index terms, hashes and titles, in `.foxx/runtime/` (L3).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from . import store as store_mod
from .acquire import foxxignore, gitdir
from .acquire.sourcesfile import source_paths
from .config import load as load_config
from .constants import fixed
from .errors import FoxxError
from .store.cachedir import runtime_dir

__all__ = ["Overlay", "compute", "current", "overlay_dir", "read_index", "recalled", "record_for"]

_ID_RE = re.compile(rb'"id":"((?:[^"\\]|\\.)*)"')
_SHA_RE = re.compile(rb'"sha":"([0-9a-f]+)"')


@dataclass(frozen=True)
class Overlay:
    """The records that replace committed ones for THIS checkout's questions."""

    #: doc id -> the record a fresh ingest would write (`nsec` stamped, no `sections`).
    records: dict
    #: doc id -> its section records (`{"id", "flen", "terms"}`), two or more only.
    sections: dict
    #: ids whose COMMITTED record must not be read: replaced or deleted.
    hidden: frozenset
    #: `records` as canonical committed lines, in id order.
    lines: tuple

    def __bool__(self) -> bool:
        return bool(self.hidden or self.records)

    def merged(self, other: "Overlay") -> "Overlay":
        """This overlay with `other` laid over it — a pending lane's "if it merged" view."""
        records = {**self.records, **other.records}
        lines = {i: store_mod.canonical_dumps(r).decode("utf-8").rstrip("\n") for i, r in records.items()}
        return Overlay(
            records=records, sections={**self.sections, **other.sections},
            hidden=self.hidden | other.hidden, lines=tuple(lines[i].encode("utf-8") for i in sorted(lines)),
        )

    def hides(self, line: bytes) -> bool:
        """The committed `line` is replaced or deleted here."""
        m = _ID_RE.search(line)
        if m is None:
            return False
        raw = m.group(1)
        doc_id = json.loads(b'"' + raw + b'"') if b"\\" in raw else raw.decode("utf-8")
        return doc_id in self.hidden

    def secs(self, doc_id: str, query_hashes: list[str]) -> list:
        """The `secs` the committed plane would give an overlay document."""
        out = []
        for section in self.sections.get(doc_id, ()):
            terms = {h: section["terms"][h] for h in query_hashes if h in section["terms"]}
            if terms:
                out.append((store_mod.reader.section_ordinal(section["id"]), list(section["flen"]), terms))
        return sorted(out, key=lambda entry: entry[0])


#: The overlay the LAST question from each checkout computed. A question builds
#: it once (`current`, in `run_query`) and everything that shows the result —
#: titles, headings, the pin, the receipt — reads the same copy through
#: `record_for` / `read_index`, so no surface shows a title the ranking did not
#: use and none re-walks the tree. Per process, per checkout; a server's next
#: question replaces it before anything reads it.
_HELD: dict[str, "Overlay | None"] = {}


def recalled(root: Path) -> "Overlay | None":
    return _HELD.get(str(root))


def record_for(root: Path, doc_id: str, committed: "dict | None") -> "dict | None":
    """`doc_id`'s record as THIS checkout's last question saw it."""
    held = recalled(root)
    if not held:
        return committed
    if doc_id in held.records:
        return json.loads(store_mod.canonical_dumps(held.records[doc_id]))
    return None if doc_id in held.hidden else committed


def read_index(root: Path) -> dict:
    """`store.read_index`, with the last question's overlay applied."""
    index = store_mod.read_index(root)
    held = recalled(root)
    if not held:
        return index
    index = {k: v for k, v in index.items() if k not in held.hidden}
    index.update({k: json.loads(store_mod.canonical_dumps(v)) for k, v in held.records.items()})
    return index


def overlay_dir(root: Path) -> Path:
    return runtime_dir(root) / fixed("overlay", "dir")


def _read_json(path: Path):
    try:
        return json.loads(path.read_bytes())
    except (OSError, ValueError):
        return None


def _write_json(path: Path, data) -> None:
    """Best effort: a read-only checkout still answers, it just re-hashes next time."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        pass


def _index_signature(root: Path) -> str:
    h = hashlib.blake2b(digest_size=fixed("overlay", "digest_bytes"))
    for path in store_mod.iter_shard_paths(root):
        st = path.stat()
        h.update(f"{path.name}:{st.st_size}:{st.st_mtime_ns};".encode())
    return h.hexdigest()


def _index_facts(root: Path) -> tuple[dict, list]:
    """`({loc: sha} of the committed `file:` records, every committed id)` off the raw bytes."""
    shas: dict[str, str] = {}
    ids: list[str] = []
    prefix = fixed("overlay", "file_prefix")
    for path in store_mod.iter_shard_paths(root):
        _, lines = store_mod.raw_record_lines(path)
        for line in lines:
            m = _ID_RE.search(line)
            if m is None:
                continue
            raw = m.group(1)
            doc_id = json.loads(b'"' + raw + b'"') if b"\\" in raw else raw.decode("utf-8")
            ids.append(doc_id)
            if doc_id.startswith(prefix):
                s = _SHA_RE.search(line)
                if s is not None:
                    shas[doc_id[len(prefix):]] = s.group(1).decode("ascii")
    return shas, sorted(ids)


def _stat_key(paths) -> str:
    """`(size, mtime_ns)` of each path, or `-` when absent, as one string."""
    out = []
    for path in paths:
        try:
            st = path.stat()
            out.append(f"{st.st_size}:{st.st_mtime_ns}")
        except OSError:
            out.append("-")
    return ",".join(out)


def _walk_inputs(root: Path, config) -> list:
    """The files whose bytes decide WHICH files are candidates (the walk's own inputs)."""
    names = [fixed("files", "config"), config.sources_file, fixed("files", "foxxignore")]
    names += [f"{fixed('files', 'config_dir')}/{n}.toml" for n in fixed("files", "config_names")]
    return [root / n for n in names]


def _walk_is_current(root: Path, walk: "dict | None", key: str) -> bool:
    """Can the manifest's own file list stand in for a fresh walk?

    Yes while the walk's inputs are unchanged and no directory it entered has had
    an entry added, removed or renamed (a directory's mtime moves on exactly
    those). An edit to a file's content moves neither, and that is the case this
    exists to make cheap.
    """
    if not walk or walk.get("key") != key:
        return False
    for rel, mtime in walk["dirs"].items():
        try:
            if str((root / rel).stat().st_mtime_ns) != mtime:
                return False
        except OSError:
            return False
    return True


def _hash_files(root: Path, manifest: dict) -> "tuple[dict, dict, dict] | None":
    """`({rel: [size, mtime_ns, sha or ""]}, {rel: bytes}, walk)` for every candidate file.

    A file whose size and mtime match the manifest keeps its recorded hash and
    is not read. `""` marks a file the walk would refuse for its bytes (empty,
    binary, non-UTF-8 and the like), so it is judged once, not every question.
    The directory walk itself is skipped while `_walk_is_current` says its
    answer cannot have moved.
    """
    manifest_files = manifest.get("files", {})
    try:
        config = load_config(root)
        key = _stat_key(_walk_inputs(root, config))
        if _walk_is_current(root, manifest.get("walk"), key):
            found = [(rel, root / rel) for rel in manifest_files]
            walk = manifest["walk"]
        else:
            entered: list[Path] = []
            dirs = source_paths(root, config.sources_file)
            found = gitdir.candidate_files(
                root, dirs, types=gitdir.read_types(root), ignores=foxxignore.read(root), entered=entered,
            )
            # The repository root and each listed path's parent too: a listed
            # folder that did not exist at this walk shows up in its parent.
            watched = {root, *(( root / d).parent for d in dirs), *entered}
            walk = {
                "key": key,
                "dirs": {
                    p.relative_to(root).as_posix() or ".": str(p.stat().st_mtime_ns)
                    for p in sorted(watched) if p.exists()
                },
            }
    except FoxxError:
        # No sources manifest, or one that does not parse: there is no list of
        # documents to compare, so there is nothing to overlay. A question is
        # answered from the index; `foxx ingest` and `foxx doctor` are where a
        # broken source list is reported, never a question.
        return None
    files: dict[str, list] = {}
    fresh: dict[str, bytes] = {}
    for rel, path in found:
        try:
            st = path.stat()
        except OSError:
            continue
        prior = manifest_files.get(rel)
        if prior is not None:
            was_size, was_mtime, _ = prior
            if was_size == st.st_size and was_mtime == str(st.st_mtime_ns):
                files[rel] = prior
                continue
        try:
            content = path.read_bytes()
        except OSError:
            continue
        reason = gitdir.skip_reason(content, rel, root)
        sha = "" if reason else store_mod.content_sha(content)
        files[rel] = [st.st_size, str(st.st_mtime_ns), sha]  # a string: Node reads this file and a double cannot hold a nanosecond clock
        if sha:
            fresh[rel] = content
    return files, fresh, walk


def current(root: Path) -> "Overlay | None":
    """The overlay for a question asked from `root`, or `None` when nothing is edited.

    Remembered for the rest of the question (`record_for`, `read_index`).
    """
    found = _current(root)
    _HELD[str(root)] = found
    return found


def _current(root: Path) -> "Overlay | None":
    return compute(root, base=root, directory=overlay_dir(root), deletions=True)


def compute(root: Path, *, base: Path, directory: Path, deletions: bool) -> "Overlay | None":
    """The overlay of `root`'s files against `base`'s committed index, cached in `directory`.

    `root == base` is a checkout's own edits (`current`). A different `root` is
    ANOTHER worktree read for the pending lane (W-307 phase 4,
    [SR-WORKTREES](../../records/0167_worktrees.md)): its files are compared to
    the ASKING checkout's index, the cache lives under the asking checkout, and
    a file `root` lacks is not a change (`deletions=False` — a worktree on an
    older branch lacks files `base` has, and that is not something it changed).
    """
    manifest = _read_json(directory / fixed("overlay", "manifest")) or {}
    signature = _index_signature(base)
    if manifest.get("index_sig") == signature:
        index_shas, index_ids = manifest["index_shas"], manifest["index_ids"]
    else:
        index_shas, index_ids = _index_facts(base)
    hashed = _hash_files(root, manifest)
    if hashed is None:
        return None
    files, fresh, walk = hashed
    wanted = {"files": files, "index_ids": index_ids, "index_sig": signature, "index_shas": index_shas, "walk": walk}
    if wanted != manifest:  # an unchanged manifest is not rewritten: a warm question writes nothing
        _write_json(directory / fixed("overlay", "manifest"), wanted)

    live = {rel: sha for rel, (_, _, sha) in files.items() if sha}
    changed = sorted(rel for rel, sha in live.items() if index_shas.get(rel) != sha)
    deleted = sorted(rel for rel in index_shas if rel not in live) if deletions else []
    if not changed and not deleted:
        (directory / fixed("overlay", "built")).unlink(missing_ok=True)
        return None

    # The cache key has two halves. `state` is what the reader can see by itself:
    # the index, which files differ, and their hashes. `inputs` is the writer's
    # half (config, PII, identifiers, decoders). A reader-only install has no
    # writer and so no `inputs`: it trusts a cache whose `state` matches.
    state = _state(signature, changed, live, deleted)
    builder = _builder()
    inputs = builder.inputs_digest(root) if builder is not None else None
    cached = _read_json(directory / fixed("overlay", "built"))
    if cached is not None and cached.get("state") == state and (inputs is None or cached.get("inputs") == inputs):
        return _assemble(cached["lines"], cached["sections"], frozenset(cached["hidden"]))
    if builder is None:
        print(fixed("overlay", "unbuilt").format(count=len(changed) + len(deleted)), file=sys.stderr)
        return None
    for rel in changed:
        if rel not in fresh:  # moved on disk since the manifest, but already hashed: read again for the build
            fresh[rel] = (root / rel).read_bytes()
    records, sections, hidden = builder.build(root, {rel: fresh[rel] for rel in changed}, deleted, index_ids)
    lines = {i: store_mod.canonical_dumps(r).decode("utf-8").rstrip("\n") for i, r in records.items()}
    _write_json(
        directory / fixed("overlay", "built"),
        {"state": state, "inputs": inputs, "hidden": sorted(hidden), "lines": lines, "sections": sections},
    )
    return _assemble(lines, sections, hidden)


def _builder():
    """The writer layer's record builder, or `None` where that layer is not installed."""
    try:
        from .ingest import overlay_build
    except ImportError:
        return None
    return overlay_build


def _state(signature: str, changed: list, live: dict, deleted: list) -> str:
    """What the reader can see by itself, as one string both readers build identically.

    Plain text, not JSON: Node computes the same string and must not have to
    reproduce Python's `json.dumps` escaping to do it.
    """
    text = "\n".join([signature, *(f"{rel}\t{live[rel]}" for rel in changed), "--", *deleted])
    return hashlib.blake2b(text.encode("utf-8"), digest_size=fixed("overlay", "digest_bytes")).hexdigest()


def _assemble(lines: dict, sections: dict, hidden: frozenset) -> Overlay:
    """An `Overlay` from the canonical line of each record (as the cache keeps them)."""
    records = {doc_id: json.loads(line) for doc_id, line in lines.items()}
    return Overlay(
        records=records, sections=sections, hidden=hidden,
        lines=tuple(lines[i].encode("utf-8") for i in sorted(lines)),
    )
