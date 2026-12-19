---
type: Analysis
description: "W-258 §1: what the live vanishing-source capture shows, and the two defects it found."
item: W-258
date: 2026-12-19
---

# W-258 §1 — analysis

**The mechanism holds on a real network path.** The loopback run
(`2026-10-04-loopback-network`) showed the parts are wired together. This run
shows the same behaviour across TLS, a proxy and a CDN, on a real takedown with
a real cache delay (3 min 32 s from delete to 404). The verdict moved from
`current` to `as-ingested` exactly when the source returned 404. The retained
bytes matched the index (`fetched_sha == indexed_sha`). The doctor row and the
`--json` block agreed with the per-answer labels.

**Specific changes, each with a repro:**

1. `src/foxx/ingest/run.py`: `known_tokens` covers only URLs that have a prior
   record. Repro: list a URL with a bad `decoder=`, run `foxx ingest`, fix the
   line, then `foxx ingest`. Before the fix: *"unchanged by validate()"* and
   0 documents, permanently. After: the document is indexed.
   Test: `tests/ingest/test_url_first_decode_failure.py`.
2. `src/foxx/query/rank.py`: `Corpus.avg_wlen` is 0.0 when `n == 0`, as
   `node/src/query/rank.mjs` already returns. Repro: `foxx setup`, ingest a tree
   with nothing indexable, then `foxx ask x`. Before the fix: `ZeroDivisionError`.
   After: *"No confident matches."*, exit 0. Test: `tests/query/test_empty_index_query.py`.

**Unresolved, stated as unresolved:** §2, a real 429. This container cannot
produce one (the proxy authenticates GitHub's API), so it needs a machine with
plain egress.
