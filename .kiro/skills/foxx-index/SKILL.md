---
name: foxx-index
description: Bootstrap, diagnose and rebuild a Foxx index — `foxx setup`, `foxx doctor` (--json, exit codes), `foxx ingest`, `foxx build`, `foxx register` (what the index holds, one line per document), what to commit from .foxx/, and how CI proves the index is current. Use for "set up foxx in this repo", "foxx doctor says", "rebuild the index", "ingest failed", "what should I commit from .foxx", or when a foxx verb refuses to run. doctor is read-only; setup writes committed files, only when asked.
---

# Building and diagnosing the Foxx index

Foxx keeps a **committed index** in `.foxx/index/` and a **disposable
accelerator** in `.foxx/runtime/`. This skill is the build side: scaffold once,
diagnose with `doctor`, write the index with `ingest`, speed it up with `build`.

Resolve the `foxx` command first — see the `foxx-usage` skill (`foxx` → `uv run foxx` → `./.venv/bin/foxx`, on Windows `.venv\Scripts\foxx.exe` → `python -m foxx`).

---

## 1 · Pick the job

| the ask | what to do |
|---|---|
| "set up foxx in this repo" | §2 `foxx setup`, then list sources (`foxx-sources`), then §4 `foxx ingest` |
| "foxx doctor says …" / a verb refuses | §3 — run `foxx doctor --json` and branch on the failing row |
| "rebuild the index" / "the index is stale" | §4 `foxx ingest`; `--full` only for the cases in §4 |
| queries are slow, or `graph`/`explain`/`path` refuse | §5 `foxx build` |
| "what is in the index" / "list every indexed document" for a script | §4b `foxx register --json` |
| "what should I commit from .foxx" | §6 |
| "make CI check the index" | §7 |

**Every verb except `setup`, `doctor`, `tune` and `output` stops when
`.foxx/config/pii.toml` is missing.** See §8 and `foxx-pii`.

---

## 2 · `foxx setup` — scaffold once

**Write-if-missing, always** — except `.foxx/config/plugins.toml`, whose rows setup adds
and pins (`updated <path>`), never removes. Each other path prints `wrote <path>`
or `kept <path> (yours; never rewritten)`. A consumer's edit is never
overwritten, so a newer template never reaches a file that already exists. Setup
writes **no** decoder or fetcher: a file you put in `.foxx/decoders/` or
`.foxx/fetchers/` overrides the declared package of the same name.

| writes | what it is |
|---|---|
| `foxx.toml` | policy: `[sources]`, `[sources.url]` (`max_parallel` is **required**), `[index]`, `[agents] install` |
| `.foxx/sources.yaml` | what is indexed — `paths:` and `urls:`, includes only; seeded with `README.md` and `docs` when they exist |
| `.foxx/config/formats.toml` · `.foxx/.foxxignore` | which files are documents · what is excluded |
| `.foxx/config/pii.toml` · `.foxx/config/refusals.toml` | redaction rules (required) · what a sign-in wall looks like |
| `.foxx/config/tune.toml` · `.foxx/config/output.toml` | ranking knobs · output defaults — the engine defaults spelled out |
| `.foxx/config/plugins.toml` | the decoder and fetcher **packages** this repo runs, pinned — proposed from your sources; setup prints the one `pip install` line and installs nothing. After a foxx upgrade, `foxx setup --pin` re-pins every row |
| `.foxx/README.md` · `.foxx/.gitignore` | the layout table · ignores `runtime/` and `acquired/` by name |
| `.git/hooks/` · `.git/config` · `.gitattributes` | **the index-update git hooks and the `foxx-index` merge driver** (W-291) — the same install `foxx hooks` does; a hook foxx did not write is kept and named `kept (yours)`; no git repo prints `run foxx hooks after git init` and exits 0. `.gitattributes` is committed and listed under the OUTSIDE note. Skip with `foxx setup --no-hooks`; the daemon is never started |

**It also writes agent files OUTSIDE `.foxx/`** — under `.claude/{skills,rules}/`,
`.agents/skills/`, `.github/{agents,instructions}/`, `.kiro/{steering,skills}/`
and a repo-root `AGENTS.md`. Setup prints them under
`note: N of those are OUTSIDE .foxx/`. **Relay that list to the user** — some of
them load into every request in the repo (Kiro steering on a Kiro CLI without
inclusion-mode support loads all of `.kiro/steering/`).

| to control agent files | use |
|---|---|
| skip them this once | `foxx setup --no-agents` |
| skip them for good | `[agents] install = []` in `foxx.toml` |
| only some vendors | `[agents] install = ["claude"]` (known: `claude`, `codex`, `copilot`, `kiro`) |

`AGENTS.md` is written only when all four vendors install, or `codex` does.

⚠ **An existing `AGENTS.md` is kept and setup prints a snippet to paste — on
every re-run, even when foxx wrote that file itself.** Check for the
`# Working with foxx in this repo` block before pasting; never paste it twice.

A repo still holding `.foxx/sources/types` gets it **converted** into
`.foxx/config/formats.toml`; delete the old file afterwards — foxx refuses while both exist.
A repo still holding `.foxx/sources/dirs` or `.foxx/sources/urls` gets both
**converted** into `.foxx/sources.yaml` (their `!` lines move to
`.foxx/.foxxignore` first), and setup removes them — every other verb refuses
while either exists.

---

## 3 · `foxx doctor` — diagnose before touching anything

**Read-only, offline, never repairs.** Each failing row's `detail` names the fix.
It re-reads every document to check the identifier families, so on a large
corpus it takes seconds and paints a `read` / `detect` bar on stderr; `--json`
stays clean, and `--no-progress` silences it (so does `foxx identifiers`).

```bash
foxx doctor --json
```

| field | meaning |
|---|---|
| `ok` | `true` when no **error**-level row failed. Same as exit code `0`; otherwise exit `1` |
| `checks[]` | `{name, ok, level, detail}` — `level` is `"error"` or `"warn"` |
| `runner` | `{running, pid, lock, lock_path, pending, last_run}` — `lock` is `free`, `held` or `stale` |
| `freshness` | verdict counts from journalled answers; `{}` means unknown, not zero |

**Branch on `ok`, then on `name`/`ok`/`level`. Never parse `detail`.**
**A warning is not a failure:** `ok:false, level:"warn"` leaves exit 0. Text
mode prints `[OK]`, `[WARN]` or `[FAIL]` per row.

| row | fails as | what it means |
|---|---|---|
| `python version` · `repo root` · `.foxx/ writable` | error | wrong interpreter · no `foxx.toml`/`.git` above cwd · `.foxx/` not writable |
| `foxx.toml loads` | error (warn if absent) | the loader's own message, verbatim — fix the key it names |
| `index not gitignored` | error | an ignore rule (usually `.foxx/*`) drops `.foxx/index` out of git |
| `types list usable` | error | `.foxx/config/formats.toml` will not load, admits nothing, or old `sources/types` remains |
| `foxxignore usable` | error on parse · warn on duplicates | the `.foxxignore` patterns parse, and a pattern written twice |
| `pii rules` | error when missing/invalid · warn when empty | ingest refuses without the file |
| `refusal rules` · `decoder bindings` | error when the file/binding will not load · else warn | a hand-written binding matching no indexed document is a warn |
| `register` | warn, never error | `.foxx/index/REGISTER` against the index beside it, in three named states: **missing** (no file), **old format** (a file without the `# foxx.register.v2` line — written before the v2 shape of 2026-10-13) and **drift** (a document with no line, a line for no document, a moved `sha`, a foreign `rules=`). **`foxx ingest` rewrites it in every case**; §4b |
| `provenance` | warn, never error | a record in the index was produced by a decoder the tree no longer carries at that version. **`foxx ingest --full` is the fix — a plain `foxx ingest` will not do it**, because the reuse key only catches a decoder that MOVED since the last run. No ledger yet is not a finding |
| `acquired plane` | **error if not gitignored** · warn near cap | fetched source bytes visible to git |
| `.foxx/ layout declared` · `output.toml present` | warn | undeclared entry under `.foxx/` · no output defaults file |
| `accelerator` | warn | not built, stale, or tracked by git — §5 |
| `background runner` · `url daemon` | warn | stale lock, failed last run, pending paths — see `foxx-maintain` |
| `url sources` · `fetcher optional functions` · `freshness verdicts` | warn | URL health and fetcher capability — see `foxx-sources` |
| `recency prior` · `ranking priors` | warn | a disclosure; **do not "fix" it by choosing values** — see `foxx-config` |

---

## 4 · `foxx ingest` — write the committed index

**Offline. Walks the `paths:` of `.foxx/sources.yaml`, carries URL records forward, rewrites
`.foxx/index/*.jsonl`, then builds the accelerator.** No `--json`: judge it by
exit code (`0` ok, `1` error, `130` interrupted), then `foxx doctor --json`.

| flag | effect |
|---|---|
| *(none)* | delta run: unchanged documents are carried forward by content sha — same bytes as a full run |
| `--full` | re-extract everything: after a foxx upgrade, for the complete term-collision check, or to migrate an index written by another foxx version |
| `--no-accelerator` | skip the derived build; results are unaffected |
| `--list-skipped` | print every skipped path as `path: reason`, then exit; writes nothing |
| `--stop` | stop a background re-index and do not run (exit 0 if none was running; clears a stale lock) |
| `--no-progress` · `--progress` | never / always paint the stderr progress bar |

**One writer at a time.** Ingest holds `.foxx/runtime/write.lock`. If a
background re-index holds it, ingest asks it to stop, waits, then runs.
Editing `.foxx/config/pii.toml` or `[index]` in `tune.toml` invalidates carry-forward automatically.

The summary line is
`ingested N docs (C changed, R carried forward), X not indexed, Y skipped, S shards written`.

- **`not indexed`** — a committed list excluded it. **`skipped`** — foxx opened
  it and could not read it (empty, undecodable); worth a look.
- **Each skip prints once**, then is recorded in `.foxx/.foxxignore` between
  `# >>> foxx: not indexed >>>` / `# >>> foxx: skipped >>>` markers.
  ⚠ **A recorded path stays ignored** after the file is fixed — delete its line.
- A document no decoder can read (an image, a scanned PDF) is queued in
  `.foxx/enrich/queue.tsv` for `foxx-enrich`.

---

## 4b · `foxx register` — what the index holds, one line per document

**Read-only, offline, no lock, writes nothing.** Prints the rows of
`.foxx/index/REGISTER` **from the index** (the records, the decoder digest table
and the URL list), so on a current index the text output *is* the file's bytes.

```bash
foxx register                                   # the file's text: 2 header lines, then loc ⇥ sha ⇥ decoder [⇥ k=v …]
foxx register | diff - .foxx/index/REGISTER      # empty = the committed register matches the index
foxx register --json                            # one JSON object per document
```

| `--json` field | meaning |
|---|---|
| `loc` | the path (file) or URL, as the index names it |
| `sha` | the document's content sha, as ingested |
| `decoder` | `{name, digest}` — `digest` is `null` for a decoder shipped with foxx, a 16-hex sha for a consumer decoder in `.foxx/decoders/` |
| `rules` | the engine's extraction rules version the file was written at (`rules=` on the format line) |
| `archived` | `true` only on documents under a source entry declared archived; absent otherwise |
| `fetch` | the fetcher name on a URL row; absent on a file row |

**Use `--json` from a script; parse the text only to diff it.** The verb takes
no question and no reader — it lists documents, never answers. Exit `1` with
`error: not inside a foxx repository` outside a root.

---

## 5 · `foxx build` — the derived accelerator

**Rebuilds `.foxx/runtime/` from the committed shards only** — no source walk,
no network. `ingest` already does this unless given `--no-accelerator`.

- **`ask` and `find` return identical results with or without it**; `ask`
  scans by default and `--fast` opts into the accelerator.
- ⚠ **`explain`, `graph` and `path` refuse without it:**
  `the graph lane needs the derived plane - run foxx build first`.
- Run it after a fresh clone or a background re-index, or when doctor says
  `stale`. It takes the write lock but **never takes over**: another writer → exit 1.

---

## 6 · What to commit from `.foxx/`

| commit | never commit |
|---|---|
| `foxx.toml`, `.foxx/index/*.jsonl`, `.foxx/index/REGISTER` | `.foxx/runtime/` — derived, rebuildable |
| `.foxx/sources.yaml`, `.foxx/config/formats.toml`, `.foxx/.foxxignore` | `.foxx/acquired/` — **fetched source bytes**, not rebuildable |
| `.foxx/config/pii.toml`, `.foxx/config/refusals.toml`, `.foxx/config/tune.toml`, `.foxx/config/output.toml` | `__pycache__/` under `.foxx/decoders/` or `.foxx/fetchers/` — **`.foxx/.gitignore` does not list these** |
| `.foxx/fetchers/*.py`, `.foxx/decoders/*.py`, `.foxx/enrich/` | |
| `.foxx/README.md`, `.foxx/.gitignore`, and the agent files if the team wants them | |

⚠ **Never ignore `.foxx/` or `.foxx/*` wholesale.** The index silently leaves git;
doctor's `index not gitignored` row exists for exactly this.
**Ingest rewrites `.foxx/.foxxignore`**, so commit it with the index.

---

## 7 · Byte-identical everywhere — and checking it in CI

**Same sources plus the same git history give byte-identical shards** —
sorted, canonical JSON, no clock. Two consequences:

1. **Record `mtime` comes from git commit times.** A shallow clone rewrites
   every record, so CI needs full history.
2. **An index ingested before the content commit is one commit behind.** Commit
   the documents, *then* ingest and commit `.foxx/` — the order the hooks in
   `foxx-maintain` produce.

```yaml
- uses: actions/checkout@v4
  with:
    fetch-depth: 0            # full history: mtimes come from git
# install the foxx-engine package the way this repo installs its other tools
- run: foxx doctor             # exit 1 = some verb will refuse this repo
- run: foxx ingest --no-accelerator --no-progress
- run: test -z "$(git status --porcelain -- .foxx/index .foxx/.foxxignore .foxx/enrich)"
```

`git status --porcelain`, not `git diff`: a new document can add an untracked
shard. ⚠ **`foxx ingest --check` is not this gate** — its exit code is always 0.
`foxx ingest --check --json` gives you `drifted`, which you can gate on; it is
still blind to files that were never indexed, which is what this gate catches.

---

## 8 · Common failures

| message contains | fix |
|---|---|
| `.foxx/config/pii.toml is missing, and foxx will not run without it` | **tell the human.** `foxx setup` writes the starter but also every other missing committed file and the agent files — run it only when asked, then relay its `wrote` lines. See `foxx-pii` |
| `.foxx/sources/types … moved to .foxx/config/formats.toml` | `foxx setup` converts it; then delete `.foxx/sources/types` |
| `.foxx/sources/dirs still exists, and foxx reads .foxx/sources.yaml now` (or `urls`) · `[sources] dirs_file was replaced by [sources] sources_file` | **tell the human**; `foxx setup` converts both lists and the key once — run it only when asked |
| `lists no file types` (ingest) · `admits nothing` (doctor) | delete `.foxx/config/formats.toml` to take the built-in default |
| `another foxx process is writing this index (lock: …)` | wait. If none is running, `foxx ingest --stop` clears the stale lock |
| `did not stop when asked` | a live writer is mid-run; wait, then re-run |
| `….jsonl:1: not valid JSON` | merge conflict markers in a shard — `foxx-maintain` §6 |
| `declares _format …` or `written by analyzer …` | `foxx ingest --full`. ⚠ Do not delete `.foxx/index/` in a repo with URL sources — those records cannot be rebuilt offline |
| a file is missing from results | `foxx ingest --list-skipped`, then check `.foxx/.foxxignore` |
| `no foxx.toml or .git found` | run from inside the repository |

---

## Don't

- **Don't hand-edit `.foxx/index/*.jsonl`.** Change the source and re-ingest.
- **Don't run `foxx setup` unasked**, and don't paste its `AGENTS.md` snippet twice.
- **Don't read a `[WARN]` as a failure.** Exit code and `ok` decide.
- **Don't commit `.foxx/runtime/` or `.foxx/acquired/`**, or ignore `.foxx/` wholesale.
- **Don't delete `write.lock` while a foxx process is running** — two writers corrupt the index.
- **Don't delete `.foxx/index/` to clear an error** when URL sources exist.
- **Don't gate CI on `foxx ingest --check`'s exit code** (gate on `--json`'s
  `drifted`), or ingest in a shallow clone.

Related skills: foxx-usage, foxx-search, foxx-answer, foxx-graph, foxx-sources, foxx-maintain, foxx-config, foxx-mcp, foxx-fetcher, foxx-pii, foxx-decoder, foxx-enrich, foxx-archived-results.
