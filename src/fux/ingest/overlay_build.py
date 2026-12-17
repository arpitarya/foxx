"""Records for the files a checkout has edited — the writer half of the freshness overlay.

**Owned by [SR-WORKTREES](../../../records/0167_worktrees.md)** (W-307 phase 3).
`overlay.py` (the reader layer) decides WHICH files differ from the index; this
module, in the writer layer because it needs extraction, builds the record a
fresh ingest would write for each — by the same calls, in the same order:
`parse_document` → redaction → `extract_fields` → hashing → edges — with `ver`,
`superseded` and `mtime` carried from the committed record. A reader-only
install has no writer layer and never reaches this file (`overlay.current`).
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from dataclasses import replace
from pathlib import Path

from .. import store as store_mod
from .. import tune as tune_mod
from ..acquire import gitdir
from ..acquire import pii as pii_mod
from ..acquire import decoderdigest
from ..acquire.sourcesfile import archived_paths
from ..config import load as load_config
from ..constants import fixed
from ..text import identifiers as ids_mod
from . import edges as edges_mod
from . import extract as extract_mod
from . import run as run_mod
from .parse import parse_document

__all__ = ["build", "inputs_digest"]



def inputs_digest(root: Path) -> str:
    """Everything outside a document's own bytes that decides its record.

    The half of the overlay's cache key a file's sha does not carry — the same
    inputs `run()` compares to decide a carried extraction is stale: the `[index]`
    caps and extraction rules, the PII ruleset, the identifier families, the
    decoder bindings and the section switch.
    """
    config = load_config(root)
    limits = tune_mod.index_limits(root)
    parts = [
        run_mod._extract_config_digest(limits, root, section_records=config.section_records),
        pii_mod.digest(pii_mod.load(root)),
        ids_mod.load(root).digest,
        json.dumps(sorted(decoderdigest.binding_digests(root).items())),
    ]
    return hashlib.blake2b("\n".join(parts).encode("utf-8"), digest_size=fixed("overlay", "digest_bytes")).hexdigest()


def _committed_record(root: Path, doc_id: str) -> "dict | None":
    path = store_mod.shard_path(root, store_mod.shard_for(doc_id))
    if not path.exists():
        return None
    needle = json.dumps(doc_id, ensure_ascii=False).encode("utf-8")
    key = b'"id":' + needle
    _, lines = store_mod.raw_record_lines(path)
    for line in lines:
        if key in line:
            record = json.loads(line)
            if record.get("id") == doc_id:
                return record
    return None


def build(root: Path, changed: dict, deleted: list, index_ids: list) -> tuple[dict, dict, frozenset]:
    """`(records, sections, hidden ids)` for the changed files, by the calls a fresh ingest makes."""
    prefix = fixed("overlay", "file_prefix")
    config = load_config(root)
    limits = tune_mod.index_limits(root)
    ids = ids_mod.load(root)
    pii_rules = pii_mod.load(root)
    archived_srcs = frozenset(archived_paths(root, config.sources_file))

    parsed = {}
    for rel, content in changed.items():
        doc = parse_document(content, rel, root)
        if doc is None:
            continue
        if pii_rules:
            body, hits = pii_mod.redact(pii_rules, doc.body)
            meta = doc.meta
            front = meta.get("title")
            if isinstance(front, str) and front:
                title, title_hits = pii_mod.redact(pii_rules, front)
                if title_hits:
                    meta = {**meta, "title": title}
                    hits = {**hits, **{k: hits.get(k, 0) + v for k, v in title_hits.items()}}
            if hits:
                doc = replace(doc, meta=meta, body=body)
        parsed[prefix + unicodedata.normalize("NFC", rel)] = (rel, content, doc)

    hidden_ids = {prefix + rel for rel in deleted} | {prefix + rel for rel in changed}
    known = (set(index_ids) - {prefix + rel for rel in deleted}) | set(parsed)
    by_basename = edges_mod.basename_index({i for i in known if i.startswith(prefix)})
    tracker = store_mod.CollisionTracker()

    records: dict[str, dict] = {}
    sections: dict[str, list] = {}
    for doc_id, (rel, content, doc) in sorted(parsed.items()):
        sha = store_mod.content_sha(content)
        prior = _committed_record(root, doc_id)
        ctx, _ = run_mod._enrichment_for(root, sha, pii_rules)
        fields = extract_mod.extract_fields(
            rel, doc, ctx, max_phrases=limits.max_phrases, root=root, ids=ids
        )
        record = store_mod.recordschema.build(
            id=doc_id, src="git", loc=rel, sha=sha, ver=(prior["ver"] + 1) if prior else 1, mode="extracted",
        )
        if archived_srcs and gitdir.is_archived_loc(rel, archived_srcs):
            record["archived"] = True
        record.update(
            {
                "title": fields.title,
                "phrases": fields.phrases,
                "terms": store_mod.hash_terms(fields.terms, tracker),
                "flen": store_mod.trim(fields.flen),
            }
        )
        abbr = run_mod._hash_abbr(fields.abbr, tracker)
        if abbr:
            record["abbr"] = abbr
        secs = run_mod._section_records(doc_id, fields.sections, tracker) if config.section_records else []
        record["edges"] = edges_mod.resolve(
            doc_id, edges_mod.scan(doc), known, by_basename, tracker.hash_of, ids=ids
        )
        if prior is not None:  # facts stamped across the corpus, carried from the committed record
            for key in ("superseded", "mtime"):
                if key in prior:
                    record[key] = prior[key]
        if len(secs) > 1:
            record["nsec"] = len(secs)
            sections[doc_id] = secs
        records[doc_id] = record
    return records, sections, frozenset(hidden_ids)
