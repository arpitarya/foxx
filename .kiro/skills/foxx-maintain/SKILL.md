---
name: foxx-maintain
description: Keep a Foxx index current — `foxx hooks` and the foxx-merge-index driver, `foxx daemon start|stop|status`, `foxx ingest --check` and `foxx ingest --no-fetch`, the background re-index, and resolving a merge conflict in .foxx/index without hand-editing. Use for "keep the foxx index up to date automatically", "install foxx hooks", "are hooks wired", "start the freshness daemon" or "merge conflict in .foxx/index". `foxx setup` installs the hooks; the daemon — only when explicitly asked.
---

# Keeping the Foxx index current

The committed index goes stale the moment content changes, and conflicts
whenever two branches touch the same shard. **Hooks** handle local edits,
**the daemon** handles URLs nobody queries, and **the merge driver** handles
branches.

Resolve the `foxx` command first — see the `foxx-usage` skill (`foxx` → `uv run foxx` → `./.venv/bin/foxx`, on Windows `.venv\Scripts\foxx.exe` → `python -m foxx`).

> ⚠ **`foxx setup` installs the hooks by default** (W-291; `foxx setup --no-hooks`
> skips them), writing into `.git/hooks/`, `.git/config` and `.gitattributes`.
> `foxx hooks` does the same job alone, for a repo set up before that change or
> one that opted out. **`foxx daemon start` leaves a process running that
> fetches every listed URL — only when a human asked.** Status reads
> (`--json`) are always safe.

---

## 1 · Pick the job

| the ask | what to do |
|---|---|
| "are hooks wired" | `foxx hooks --json` — §2 |
| "install foxx hooks" / "keep it up to date automatically" | `foxx setup` already did, unless `--no-hooks` or the repo predates it: `foxx hooks`, then verify with `--json` — §2, §3 |
| "start the freshness daemon" | `foxx daemon start` — §4 |
| "is the index stale" | `foxx ingest --check` — §5 |
| "merge conflict in .foxx/index" | §6. Never edit the JSONL |
| "check it in CI" | §7 |

---

## 2 · `foxx hooks` — the wiring

| command | does |
|---|---|
| `foxx hooks` · `foxx hooks --install` | writes the three hooks and registers the merge driver |
| `foxx hooks --status` | prints what is wired |
| `foxx hooks --json` | the same, machine-readable — **and installs nothing** |
| `foxx hooks --uninstall` | removes only what foxx wrote |

| hook | runs | effect |
|---|---|---|
| `post-commit` | `foxx ingest --spawn-runner` | records the commit's changed paths, spawns a detached re-index, **returns at once** |
| `post-merge` | `foxx ingest` inline | re-derives the index from the merged content |
| `post-checkout` | `foxx build` | refreshes only the derived accelerator |

**Plus the merge driver:** `merge.foxx-index.driver = foxx-merge-index %O %A %B %P`
in the repo's **local** git config, and this line appended to `.gitattributes`:

```
.foxx/index/*.jsonl merge=foxx-index
```

```json
{"gitattributes": true, "hooks": {"post-checkout": "foxx", "post-commit": "foxx", "post-merge": "foxx"}, "merge_driver": "foxx-merge-index %O %A %B %P", "python": {"post-checkout": "ok", "post-commit": "ok", "post-merge": "ok"}}
```

**Wired means all three hooks are `"foxx"`, `merge_driver` is not
`"unregistered"`, and `gitattributes` is `true`.** A hook reads `"other"` when
a file exists that foxx did not write. `python` is `ok`, `missing` (the pinned
interpreter is gone) or `unpinned` (written before W-276): anything but `ok`
means run `foxx hooks --install` again.

- **Never clobbers.** A hook without foxx's marker line is left alone and
  printed as `REFUSED <hook>`; **exit is still 0**, so check `--json`. Ask
  the user: move their hook aside and re-run, or call `foxx ingest` from it.
- **`--uninstall`** deletes marked hooks and the `merge.foxx-index` config
  section, and **leaves `.gitattributes` alone**.
- **Nothing here is cloned.** Every teammate runs `foxx setup` (or `foxx hooks`)
  once; commit the `.gitattributes` line so their merges use the driver. No git
  repo yet: `foxx setup` prints `run foxx hooks after git init` and exits 0.

**A hook runs the Python that installed it, not whatever `foxx` is on PATH**
(W-276). `foxx hooks --install` writes that interpreter's absolute path into
each hook, so a commit from an IDE, an agent or a shell without the venv still
re-indexes. PATH is only the fallback, for when that interpreter is gone.

⚠ **Re-run `foxx hooks --install` after you move or rebuild the venv.** If the
pinned interpreter is gone and no `foxx` is on PATH, the hook prints
`foxx: hook skipped - … run 'foxx hooks --install' …` and exits 0. If the `foxx` it
finds fails (for example a pyenv shim for another Python), it prints
`foxx: the background re-index did not start (exit N)`. **`foxx doctor`'s
`git hooks` row** flags both cases, and flags hooks written before W-276 that
have no pinned path. The merge driver is still resolved on PATH: without
`foxx-merge-index` on PATH the merge prints `not found` and falls back to a
plain conflict.

⚠ **If `.foxx/config/output.toml` turns JSON on by default** (`[cli.json] enabled = true`),
a bare `foxx hooks` only reports. Use `foxx hooks --install --no-output-config`.

---

## 3 · What happens after each commit

1. `git commit` → stderr: `foxx: re-indexing in the background (N changed path(s) pending)`.
   A `foxx: NOT re-indexing - a dead process … holds …` line means a killed run
   left its lock: run `foxx ingest --stop`. **No line at all means the hook did
   not run** — check `foxx doctor`'s `git hooks` row.
2. The detached runner takes `.foxx/runtime/write.lock`, re-ingests, and exits.
   **It rewrites `.foxx/index/` in the working tree and commits nothing.**
3. **Commit `.foxx/index/`, `.foxx/.foxxignore` and `.foxx/enrich/` as a follow-up commit.** The
   index lags content by one commit on purpose: a `post-commit` index never
   captures half-staged work.
4. **The background run does not rebuild the accelerator** — run `foxx build`
   (`ask` stays correct meanwhile; `graph`/`explain`/`path` need it).

**Watch it with `foxx doctor --json`** — the `runner` block:

| field | values |
|---|---|
| `running` · `pid` | a live re-index and its pid |
| `lock` | `free`, `held`, or `stale` — a killed runner left its lock |
| `pending` | changed paths not yet re-indexed |
| `last_run` | `null` or `{outcome: ok\|stopped\|failed, …}`; `failed` carries `error` |

- **`foxx ask` says so on stderr** while work is pending: `foxx: N changed path(s) pending re-index`.
- **An explicit write wins.** `foxx ingest`, `add` and `remove` stop a
  live runner cooperatively, then run. `foxx ingest --stop` stops it without
  running and clears a stale lock.
- **`foxx answer` remembers what it cited.** A repeat prints
  `note: nothing has changed since you last asked this.` or which sources moved.
  A report on stderr, never a replayed answer.
- 🔴 **No hook ever touches the network, and since 3.0 that takes a flag.**
  `foxx ingest` absorbed `foxx update`, so the bare verb fetches — `foxx hooks`
  therefore writes **`foxx ingest --no-fetch`** into `post-merge`, and
  `post-commit` spawns a detached runner that is offline by construction. The
  daemon writes the bare verb. **Split by caller, not by flag default.** A URL
  line added by hand waits for a `foxx ingest` you run, or for the daemon.

---

## 4 · `foxx daemon` — the URL freshness clock

**Answer-time checks only reach URLs someone asks about. The daemon re-fetches
the rest on a timer.** It lives in the repo — started with the current
interpreter, never installed as a service, never started by setup or hooks.

| command | does | exit |
|---|---|---|
| `foxx daemon start` | spawns it; sweeps now, then every `[sources.url] sweep_minutes` (default 60) | 0, also when already running |
| `foxx daemon` · `foxx daemon status` | what it is doing; add `--json` | 0 |
| `foxx daemon stop` | asks it to stop at a safe point — never kills | 0; **1 if it has not exited within 30 s** |

```json
{"running": true, "pid": 4242, "last": {"outcome": "ok", "fetched": 5, "skipped": 2, "reason": "2 skipped, first: ..."}}
```

- **`last.outcome`** is `ok`, `busy` (another writer held the lock — not an
  error), `failed` (`reason` carries the exception) or `stopped`. `last` is
  `null` before the first sweep.
- ⚠ **`skipped` is not a failure count** — it includes files the lists exclude and
  pinned URLs. For URLs that failed, read `reason` and the `url sources` row of
  `foxx doctor --json`.
- Each sweep takes the same `write.lock`, re-fetches every listed URL except
  `update=never` lines, and **writes `.foxx/index/` directly** — commit it like
  a hook's output. Sweeps do not rebuild the accelerator.

---

## 5 · `foxx ingest --check` — drift, read-only

```bash
foxx ingest --check            # or: foxx ingest --check docs/rollback.md
foxx ingest --check --json     # {"drifted": [...], "fresh": N, "unchecked_urls": N}
```

**Offline, and it writes nothing.** Each indexed file's bytes are compared with
its record: `stale <loc> index xxxx… · disk yyyy…`, `gone <loc> indexed, not on disk`,
then `N stale.` or `nothing has drifted.` URL documents are counted on stderr, not checked.

⚠ **Always exit 0 — in `--json` too — and blind to files not yet indexed.**
Exit 0 is deliberate: drift is a fact, and a non-zero exit would make *your docs
changed* look like a broken command to every script that checks status. **Read
`drifted` in the JSON**, or treat any `stale`/`gone` line as drift; for a yes/no
gate use §7.

**Reconcile with `foxx ingest`** — it re-ingests and re-fetches only URLs
recorded as changed (every URL when nothing is recorded yet); `--refetch-all`
fetches all. It touches the network — see `foxx-sources`.

⚠ **`--check` and `--list-skipped` are two exit-early flags on one verb now.**
Given both, `--check` wins.

### `.foxx/runtime/ingest-log.jsonl` — what read each document

One line per document the last ingest consumed: its `decoder` (and version),
its `fetcher` for a URL, `raw_sha`, `raw_bytes`, `wlen`, an `outcome`
(`indexed` · `reused` · `skipped:<reason>`) and a `run_seq`. **Gitignored,
derived, advisory** — delete it and nothing is lost; the next ingest writes it
again.

```bash
jq -r 'select(.outcome|startswith("skipped")) | .loc + "  " + .outcome' \
  .foxx/runtime/ingest-log.jsonl          # why nothing was indexed from a path
jq -r '.decoder' .foxx/runtime/ingest-log.jsonl | sort | uniq -c
```

**It is the one place that answers *"which decoder, at which version, produced
THIS record, from which bytes, fetched by what"*** — a question `docs.jsonl`,
`decoder-digests.json` and `url-state.json` each answer a third of.
`foxx doctor`'s `provenance` row reads it; **nothing at query time does.**

⚠ **A `reused` row carries the decoder that produced the record, not the
tree's current one.** That is deliberate — the other way round, the doctor row
could never fire.

---

## 6 · Merge conflict in `.foxx/index/`

**The driver merges shards record by record:** one-sided adds union, a
deletion beats an untouched side, a side identical to the ancestor yields,
higher `ver` wins. **It refuses** — conflict markers, exit 1,
`foxx: cannot merge <shard>` — when one document changed on both sides at the
same `ver`, a delete races an edit, or both added it differently. A shard also
conflicts when the driver is unregistered, not on PATH, or both branches
created the same shard file.

⚠ **`foxx ingest` cannot read a shard with conflict markers** — it stops with
`carries unresolved merge conflict markers`, which is what the driver's own
refusal tells you to expect. **Take one side whole first**, then let ingest
re-derive:

```bash
# 1. resolve and `git add` the content conflicts (docs, .foxx/sources.yaml) first
shards=$(git diff --name-only --diff-filter=U -- .foxx/index)
git checkout --ours -- $shards && git add $shards
# 2. conclude the merge when the human is ready — ingest AFTER the merge commit,
#    so record mtimes see history from both branches
foxx ingest                      # rewrites every record from the merged content
git add .foxx/index .foxx/.foxxignore .foxx/enrich   # commit when asked
```

- **Which side you keep does not matter for file documents** — ingest
  re-derives them. For a `url:` record the kept side stands until the next `foxx ingest`.
- **`post-merge` does not run on a conflicted merge** — the manual `foxx ingest` is the only re-index.

---

## 7 · CI — prove the committed index is current

```yaml
- uses: actions/checkout@v4
  with:
    fetch-depth: 0            # record mtimes come from git history
# install the foxx-engine package the way this repo installs its other tools
- run: foxx ingest --no-accelerator --no-progress
- run: test -z "$(git status --porcelain -- .foxx/index .foxx/.foxxignore .foxx/enrich)"
```

- **A shallow clone changes every record's `mtime`** and fails this check falsely.
- **Commit content first, then the index** — the order §3 produces. An index
  ingested before the content commit is one commit behind and fails too.
- **CI never installs hooks or starts the daemon.** Nothing in CI needs the network.

---

## Don't

- **Don't hand-edit or line-splice `.foxx/index/*.jsonl`** — a spliced record is one no ingest produced.
- **Don't run `foxx ingest` on a shard that still holds conflict markers** — check out a side first.
- **Don't start the daemon unasked.** A repo set up with `--no-hooks` chose that; run `foxx hooks` there only when asked.
- **Don't trust `foxx hooks` exit 0** — `REFUSED` lines exit 0 too. Read `--json`.
- **Don't delete `write.lock` while a runner or daemon is alive** — `foxx ingest --stop` is the safe clear.
- **Don't kill the daemon** — a kill mid-write can leave a partial shard. Use `foxx daemon stop`.
- **Don't gate CI on `foxx ingest --check`'s EXIT CODE** — it is always 0. Gate
  on `--json`'s `drifted` being empty, or use §7.

Related skills: foxx-usage, foxx-search, foxx-answer, foxx-graph, foxx-sources, foxx-index, foxx-config, foxx-mcp, foxx-fetcher, foxx-pii, foxx-decoder, foxx-enrich, foxx-archived-results.
