---
type: Report
description: "W-258 §1 (B-124 live): a real source taken down mid-run; the as-ingested verdict, the journal share and the doctor row on a real network path."
item: W-258
date: 2026-12-19
classification: informed
---

# W-258 §1 — a source that disappears (report)

**Bars:** [`PRE-REGISTRATION.md`](PRE-REGISTRATION.md), frozen before any
journalled answer was read. **Verdict:** [`VERDICT.md`](VERDICT.md).
**Classification:** `informed`. The sample is Claude's cloud container, not
Arpit's Mac.

## What ran

- **Engine:** `foxx` 7.0.0 from `main` at `767761f`, plus the two fixes below.
  Both fixes landed in the same change as this run.
- **Corpus:** seven `url:` sources on `raw.githubusercontent.com`
  (`fetch=http`, `decoder=prose`, `keep=true`, `ttl=0`), reached through the
  container's egress proxy: real TLS, a real proxy and a real CDN.
- **Phase A** (2026-12-19, all seven reachable): 24 questions, each run with
  `foxx answer --journal`, journalled 70 verified citations.
- **Takedown:** the page was deleted at 08:28:00Z (commit `74976fc`). Its raw URL
  first returned 404 at 08:31:32Z, which is the CDN's cache window
  ([`evidence/takedown.txt`](evidence/takedown.txt)).
- **Phase B:** the same 24 questions journalled another 70 citations.

## Results

| bar | measured | result |
|---|---|---|
| A1 · as-ingested share < 0.25 with every source reachable | 0 of 70 (0 %), `doctor-A.json` | ✅ |
| B1 · the taken-down page is `as-ingested`, retained bytes match | 2 of 2 of its citations `as-ingested`; each receipt has `fetched_sha == indexed_sha` and the note `HTTP Error 404: Not Found` | ✅ |
| B2 · doctor counts it and names the share | `freshness: {as-ingested: 2, current: 138}`; the row reads *"140 verified citation(s) journalled: as-ingested 2, current 138 - as-ingested 1%"* | ✅ |
| B3 · every reachable page stays `current` | 68 of 68 in phase B and 70 of 70 in phase A | ✅ |

Per-query rows, one per question per phase, are in `evidence/per-query.jsonl`
(48 rows, 48 pass). They hold the question, the cited document and its label. The journal itself is gitignored (L9) and is not
copied here.

**Headroom: not a paired run.** No arm is compared with another, so no query
could have flipped between arms. Each row is checked against its own expected label.

## Two defects the setup ran into, both fixed in this change

1. **A URL whose first fetch never became a record was never fetched again.**
   This corpus was first listed with `decoder=markdown`, which is not a decoder.
   That run fetched all seven URLs and stored their validators, but indexed
   nothing. After the line was fixed, every later `foxx ingest`, `--refetch-all`
   included, reported *"7 URL(s) unchanged by validate(); no body fetched"* and
   indexed 0 documents, permanently. The cause: `validate()`'s "unchanged" means
   "keep the record you have", but no record existed.
   `ingest/run.py` now offers a URL to `validate()` only when it has a prior record.
2. **Every query crashed on an index with no documents.** `foxx setup` followed by
   an `ingest` that indexes nothing, then `ask`, `find` or `answer`, raised
   `ZeroDivisionError` in `Corpus.avg_wlen`. The Node reader already
   returned 0.0 there and printed *"No confident matches."* Python now matches it.

## What this does not show

- **§2 (a real 429) was not run.** The container's proxy authenticates GitHub API
  calls (`X-Ratelimit-Limit: 15000`), so the 60/h unauthenticated limit cannot be
  hit. No other public host that rate-limits is reachable from here. It still
  needs a machine with plain egress.
- This was one outage, of one page, on one CDN. The veto question (*does
  `as-ingested` exceed a quarter on a corpus whose sources are all reachable?*)
  now has one real data point, at 0 %. That is not a usage history.

## Authorship

| artifact | author | could reach |
|---|---|---|
| bars (PRE-REGISTRATION) | Claude Code (Opus 5.5), copied from W-258 §1 | none of this run's outputs |
| questions, corpus, vanishing page | the same session | none (no golden set, no prior scores) |
| this report and the analysis | the same session | the run's own outputs |

`informed`: one session wrote the bars, built the corpus and read the results,
and the sample is one machine.

## Reproduce

```bash
# a scratch repo; foxx from this tree; the http fetcher copied in
git init w258 && cd w258 && foxx setup --no-agents --no-hooks
mkdir -p .foxx/fetchers && cp <tree>/packages/foxx-fetcher-http/src/foxx_fetcher_http/__init__.py .foxx/fetchers/http.py
foxx add <raw-url> --fetch http --decoder prose --ttl 0 --no-ingest   # x7, one a page you control
foxx ingest
while read q; do foxx answer "$q" --journal --json; done < evidence/questions.txt; foxx doctor --json
# delete the page you control; wait for 404
while read q; do foxx answer "$q" --journal --json; done < evidence/questions.txt; foxx doctor --json
```
