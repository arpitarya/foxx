---
name: foxx-config
description: Read, explain and diagnose Foxx configuration — foxx.toml, .foxx/config/tune.toml (`foxx tune`) and .foxx/config/output.toml (`foxx output`), precedence, validation errors, and judging a tuning change honestly. Use for "change foxx defaults", "always show the confidence band", "tune ranking weights", "what does this foxx.toml key do", "foxx.toml won't load". Explaining is always fine; edits change ranking for everyone, so make them ONLY when explicitly asked.
---

# Configuring Foxx

Resolve the `foxx` command first — see the `foxx-usage` skill (`foxx` → `uv run foxx` → `./.venv/bin/foxx`, on Windows `.venv\Scripts\foxx.exe` → `python -m foxx`).

> ⚠ **These files are committed. An edit changes what every teammate, CI job
> and agent in this repo gets back.** Reading and explaining them is always
> fine. Change one only when a human asked for that change by name.

---

## 1 · Which file owns the question

| the ask | file | how it is written |
|---|---|---|
| where documents come from, how URLs are fetched, which agent files `foxx setup` installs | `foxx.toml` | `foxx setup`, once |
| which documents come back first, confidence floors, how much of a document is indexed | `.foxx/config/tune.toml` | `foxx setup` once; `foxx tune` prints the defaults |
| how results are shown — band, top, json, sections, hops | `.foxx/config/output.toml` | `foxx setup` once; `foxx output` prints the defaults |
| what is redacted from the index | `.foxx/config/pii.toml` | see `foxx-pii` |
| which IDs are kept whole however typed (`RF 118` = `RF-118`) | `.foxx/config/identifiers.toml` | `foxx setup` once, both tables empty; `[user]` by hand (it wins), `[detected]` only by `foxx identifiers --write`. **Changes the index** — `foxx ingest` after, and `foxx doctor` says when the index was built under other families |

**Foxx never rewrites any of them.** `foxx tune` and `foxx output` read no
repository — they print the **engine defaults**, not this repo's values.
All four are committed; only `.foxx/runtime/` and `.foxx/acquired/` are local.

**See what this repo changed from the defaults:**

```bash
diff <(foxx tune) .foxx/config/tune.toml
diff <(foxx output) .foxx/config/output.toml
foxx doctor --json    # rows: "foxx.toml loads", "output.toml present", "ranking priors"
```

**`foxx doctor`'s `tune.toml loads` row is the fastest check.** It quotes the
loader's own refusal. ⚠ **A broken tune file does not stop `foxx ingest`** — it
reads only `[index]` — so an index can be clean while every query in the repo
refuses.

⚠ **`foxx ask` and `foxx find` keep answering on a `foxx.toml` that `foxx ingest`
refuses.** A query succeeding proves nothing about `foxx.toml`; the
`foxx.toml loads` row in `foxx doctor --json` does.

---

## 2 · `foxx.toml` — policy

| key | default | meaning |
|---|---|---|
| `[sources] sources_file` | `.foxx/sources.yaml` | the committed include list — paths and URLs. `dirs_file` / `urls_file` are refused by name; `foxx setup` converts them |
| `[sources.url]` *(table)* | absent | its **presence** enables URL ingestion |
| `routes` | `{}` | host pattern -> fetcher stem, consulted by `foxx add`. 🔴 **`fetcher` was DELETED 2026-09-20** — there is no default fetcher, every URL entry states its own `fetch`, and a repo still carrying the old key fails to load by name. ⚠ **There is no `decoder` key either, and never was**: a URL line states `decoder=<stem>` too (mandatory, 2026-09-21), and a decoder is a fact about one document's format rather than a policy about reaching a host |
| `max_parallel` | **none — required** | integer ≥ 1; effective value is `min(this, fetcher's MAX_PARALLEL)` |
| `keep` | `true` | retain fetched bytes in `.foxx/acquired/` |
| `ttl` | `"24h"` | the URL's declared freshness window — `0` or an integer + `s`/`m`/`h`/`d`; read `answer`'s verdict rather than assuming it (see `foxx-answer`) |
| `update` | `"auto"` | `"never"` pins these URLs: `foxx ingest` does not fetch them |
| `fetch_at_answer` | `true` | `false` = `foxx answer` never opens a socket for these URLs; it verifies against `.foxx/acquired/` instead |
| `enrich` | `false` | whether `foxx enrich` plans work for these URLs |
| `sweep_minutes` | `60` | how often `foxx daemon` re-checks URLs |
| `acquired_max_bytes` | store default | byte cap on `.foxx/acquired/` |
| `[sources.url.config]` | `{}` | handed **verbatim** to the fetcher's `configure()`; foxx reads no key in it |
| `[index] shards` | `256` | documents the value; any other number is an error |
| `[index] section_records` | `false` | `false` = whole documents only. `true` = ingest also writes `.foxx/index/sections/`, which `.foxx/config/tune.toml [ranking] section_weight` reads. **It changes committed bytes**: after flipping it, a plain `foxx ingest` refuses, so run `foxx ingest --full`. `section_weight > 0` with this `false` is a hard error. **To turn sections on:** set this `true`, run `foxx ingest --full`, and set `section_weight = 1.0`, the measured value (W-278: no question lost, +6 of 165 at rank 1) |
| `[agents] install` | all of `claude`, `codex`, `copilot`, `kiro` | vendors `foxx setup` writes files for; `[]` = none |

**`keep`, `ttl`, `update` and `enrich` are source-wide defaults** — a
line in the URL list that sets the same attribute wins for its own URL.
**`fetch_at_answer` and `acquired_max_bytes` are not**: they have no line-level
form, so the `foxx.toml` value is the only value.

⚠ **Three keys sound like one knob and are three.** Getting them confused
configures the opposite of what was meant:

| you want | the key |
|---|---|
| check a citation less often, but still go out | `ttl` — a duration, ask-time |
| stop re-fetching the page for the **index** | `update = "never"` — update-time. It does **not** keep `answer` offline |
| never touch the network when **answering** | `fetch_at_answer = false` — ask-time |

**`fetch_at_answer = false` is only worth having with `keep = true`.** With
retained bytes, every `url:` citation comes back `as-ingested` — verified
against the exact input its record was built from. Without them, every one is
`unverified`. Foxx does not refuse the combination; `foxx doctor`'s
`pinned url bytes` row counts it.

⚠ **It is not `--no-refer`.** That flag turns the refer plane off — no passage
re-scoring, no line ranges, no verification. `fetch_at_answer = false` keeps all
of that and only removes the socket.

**Refused by name, with the new home in the message:** `[ranking]`, `[decode]`,
`[dense]`, `[sources] dirs`, `[sources] types_file`, `[sources.url] urls`,
`[sources.url] middleware`.

⚠ **Any other unknown key is REFUSED by name**, and the error lists what is
legal at that level. `metta = "plain"` fails the load rather than sitting
inert — a key quietly not read is a setting its author believes is in force.
Ranking and index-limit keys live in `.foxx/config/tune.toml`, which refuses unknown
keys the same way.

---

## 3 · `.foxx/config/tune.toml` — ranking, plus index limits

| table | keys (engine default) | read by |
|---|---|---|
| `[bm25f]` | `k1` 1.2 (> 0) · `b` 0.75 (0–1) · `body` 1.0 · `heading` 3.0 · `title` 2.0 · `path` 1.5 · `ctx` 1.0 (≥ 0; 0 ignores the field) | `ask` `find` `answer`, MCP |
| `[ranking]` | `rerank_weight` 0.0 (off) · `expand_weight` 0.2 — both ≥ 0 | same |
| `[graph]` | `damping` 0.85 · `iterations` 3 · `laziness` 0.5 · `hop_decay` 0.5 · `expand_limit` 10 · `seed_depth` 5 | `graph` (`path` reads `hop_decay`) |
| `[refer]` | `budget` 8000 · `per_doc_fraction` 0.5 · `min_passage_bytes` 120 < `max_passage_bytes` 4000 | `answer` |
| `[confidence]` | `separation_floor` 0.1 · `doc_coverage_floor` 0.0 | the **band** only — never a score or an order |
| `[index]` | `max_phrases` 32 · `max_table_rows` 20000 | **`foxx ingest`** |
| `[priority]` | `"<source entry>" = <weight>`, unlisted = 1.0 | `ask` `find` `answer` |

- **`expand_weight` is a no-op unless a caller passes `--expand`.** `0` turns
  expansion off even when one is passed.
- **`[priority]`:** weight must be > 0 (zero means exclude — that belongs in the
  source list, see `foxx-sources`). Matched as a **string prefix of each result's
  `loc`**, longest entry wins — so `"docs"` also matches `docs-old/…`; write
  `"docs/"`.
- ⚠ **`[index]` changes the committed index.** The next `foxx ingest`
  re-extracts every document, and `--no-tune` does not undo it.
- **Absent file or absent key = the engine default.** An unknown table or key
  is an error; up to ten value errors are reported together.
- 🔴 **All three `[ranking]` DOCUMENT priors were REMOVED on 2026-09-13** —
  `superseded_weight`, `archived_weight`, `recency_half_life_days` — and each is
  refused **by name**, not as an unknown key. **Delete the lines; ranking is
  unchanged**, because every one of them shipped as a no-op.
  - **Why:** measured across 26 intent-split probes, every value that perfects
    *current-seeking* dismantles *history-seeking* one probe for one; at a
    half-life of a year or less, history-seeking goes to **0 of 13**. A
    per-document multiplier cannot carry a per-query distinction.
  - **The FACTS are untouched and are what you branch on:** `archived: bool` on
    every JSON hit (and `[archived]` in prose), the `superseded` property and
    `supersedes:` frontmatter, the graph edge, `foxx explain`, and `mtime` on
    every record. At an **equal score** the declared tie-break still puts a
    live document above a retired one and a newer above an older.
- **`--no-tune`** (on `ask`, `find`, `answer`, `graph`, `path`) ignores the
  file — the *"is it me or the config?"* switch.
- **Receipts:** `foxx answer --receipt --json` records `receipt.predicate.inputs.tune`
  — the sha256 of the file's bytes, or `"none"` when absent. **Any byte
  change, a comment included**, makes `foxx verify <receipt> --json` report
  `verdict: "drifted:config"`.

---

## 4 · Judging a tuning change honestly

**Rule: compare per query, by rank, against a list written down before the
edit.** Scores are not comparable across settings; an average hides a query
that broke.

1. **Before editing**, write the queries and the `loc` you expect first.
2. **Check the prior can act here.** The `ranking priors` row in
   `foxx doctor --json` names each prior switched off and how many documents
   declare its input; **0 documents means changing it changes nothing**.
3. **Capture both arms**, scratch output outside the repo:

   ```bash
   while IFS= read -r q; do
     foxx ask "$q" --json --top 5 --no-output-config |
       python3 -c 'import json,sys; print(" ".join(r["loc"] for r in json.load(sys.stdin)["results"]))'
   done < queries.txt > /tmp/before.txt
   # edit ONE key in .foxx/config/tune.toml, re-run into /tmp/after.txt, then:
   diff /tmp/before.txt /tmp/after.txt
   ```

4. **Report fixed and broken counts separately.** Two fixed and two broken is
   not an improvement; a handful of flips on a small set is *no detected change*.
5. **For one query, `foxx ask "<q>" --why --json`** gives
   `derivation.documents[].rank` beside `rank_untuned` (present when a tune
   file exists; absent means not computed). ⚠ The untuned arm is the **engine
   defaults**, not your previous file.

---

## 5 · `.foxx/config/output.toml` — how results are shown

| table | keys (default) | reaches |
|---|---|---|
| `[cli]` | `band` false · `top` 5 | `band`: ask/find/answer · `top`: ask/find |
| `[cli.ask]` | `explain` false · `sections` true | ask |
| `[cli.path]` | `hops` 2 | path |
| `[cli.answer]` | `no_refer` false · `journal` false | answer |
| `[cli.json]` | `enabled` false | `--json` on ask, find, answer, explain, graph, path, doctor, hooks, daemon |
| `[mcp]` | `top` 5 | `foxx mcp` only |

**Precedence, highest first:**

```text
CLI flag -> [cli.json.<verb>] -> [cli.json] -> [cli.<verb>] -> [cli]     (JSON tables only when JSON is on)
tool argument -> [mcp]                                                   (MCP inherits nothing from [cli])
```

- **A present file is the only source.** A key a verb needs and the file does
  not set is an error naming where to add it. An **absent** file means engine
  defaults, and `doctor` warns `output.toml present`.
- **`--no-output-config`** bypasses the file on `ask`, `find`, `answer`,
  `explain`, `graph`, `path`, `doctor`, `hooks`, `daemon` and `mcp`.
- **A one-verb key at `[cli]` is refused** — `explain` belongs under `[cli.ask]`.
  Also refused: `json` (use `[cli.json] enabled`), `no_tune`, `tune`,
  `no_output_config`, `fast`, `scan`, `no_progress`; under `[mcp]`, `band` and `json`.
- **MCP:** the confidence block is always on. `[mcp]` is read once when
  `foxx mcp` starts — **restart the server after an edit**.

**"Always show the confidence band":**

```toml
[cli]
band = true
```

⚠ **`[cli.json] enabled = true` turns JSON on for `doctor`, `hooks`, `daemon`
and the graph verbs too, and there is no `--no-json`.** Scope it — keep the
shared key, since every JSON-capable verb needs one:
`[cli.json] enabled = false` plus `[cli.json.ask] enabled = true`.

---

## 6 · Error → fix

Every one exits `1` and names the file. **Quote the message; fix what it
names.**

| message contains | do |
|---|---|
| `[ranking] moved to .foxx/config/tune.toml` | move the keys into tune's `[ranking]`, delete the table |
| `[decode] moved to .foxx/config/tune.toml` | move `max_table_rows` to tune's `[index]` |
| `max_parallel must be present` | add `max_parallel = 4` under `[sources.url]` |
| `unknown table(s)` / `unknown key(s)` (tune) | fix the spelling; `foxx tune` lists every key |
| `field weights lost the _weight suffix` | rename `heading_weight` → `heading`, etc. |
| `does not set` (output.toml) | add the named key where the message says |
| `unresolved merge conflict` | resolve by hand, keep one side |
| `invalid TOML` | fix the syntax at the reported line |

---

## Don't

- **Don't redirect `foxx tune` or `foxx output` over an existing file.** They print
  engine defaults and would erase this repo's choices. Merge by hand.
- **Don't edit a config file as a side effect** of another task.
- **Don't put tune keys in `foxx.toml`** — outside the refused tables, an unknown key there is ignored silently.
- **Don't lower `separation_floor` to make answers read `grounded`.** It makes
  foxx quieter about not knowing; it makes nothing better.
- **Don't claim a tuning win from one query or an average score.**
- **Don't take a working `foxx ask` as proof `foxx.toml` is valid** — check `foxx doctor --json`.
- **Don't forget to restart `foxx mcp`** after changing `[mcp]`.

`archived_weight` scales documents declared archived (1.0 = no effect); to read a
result carrying `archived: true`, follow the `foxx-archived-results` policy.

Related skills: foxx-usage, foxx-search, foxx-answer, foxx-graph, foxx-sources, foxx-index, foxx-maintain, foxx-mcp, foxx-fetcher, foxx-pii, foxx-decoder, foxx-enrich, foxx-archived-results.
