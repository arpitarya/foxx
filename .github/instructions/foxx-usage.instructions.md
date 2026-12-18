---
applyTo: "**"
---

# Running Foxx

Apply this before running any `foxx` command, whenever `foxx` is reported as
not found, and whenever a foxx command fails and you are about to fall back
to grep or ripgrep.

Foxx is a committed BM25F index of this repository's documentation. It ships
**inside the repo**, so if the repo is here the index is here. Your job is to
query it rather than guess about this project's history or design.

## 1. Resolve the command FIRST - this is the step that gets skipped

**`foxx` is a console script.** It exists only where the installing
environment's `bin/` is on `PATH`. A repo whose foxx lives in an unactivated
`.venv/` has a working engine and a committed index, and a bare `foxx` still
answers `command not found`.

**Do not read that as foxx being absent.** Walk this ladder and stop at the
first rung that answers:

| # | try | when this is the one |
|---|---|---|
| 1 | `foxx --version` | a venv is active, or foxx is installed globally (pipx, uv tool, system) |
| 2 | `uv run foxx --version` | a uv-managed repo - resolves without anyone having activated anything |
| 3 | `./.venv/bin/foxx --version` | the venv exists and is NOT active |
| 4 | `python -m foxx --version` | the package is importable but no script was installed |

**On Windows, rung 3 is `.venv\Scripts\foxx.exe --version`.** Different path, not
a footnote.

Three rules that make the ladder safe rather than clever:

- **Probe with `--version`, and cache the winner for the whole session.** Never
  `which foxx` - that answers *is there a file*, not *does it run*, and a stale
  shim from a deleted venv passes it. Never `foxx doctor` as the probe either:
  it is the heaviest verb, it can legitimately exit non-zero on a healthy
  install, and it needs a repo root the probe must not presuppose.
- **NEVER activate anything and NEVER install anything.** Do not activate the
  virtualenv, do not modify the `PATH` variable, do not install or reinstall the
  package. Call the absolute path from rung 3 instead. Mutating the user's shell
  so a read-only query can run is a side effect nobody agreed to - and in a
  non-interactive subshell it usually does not even persist to the next command.
- **If every rung fails, say which ones you tried.** The sentence is
  *"foxx could not be invoked - tried `foxx`, `uv run foxx`, `./.venv/bin/foxx`,
  `python -m foxx`"* - never a claim that the package is absent. Then fall
  back to ordinary search, and **say that you fell back**. A silent fallback is
  indistinguishable from an honest answer, which is the failure this whole
  section exists to prevent.

## 2. Pick the verb

| verb | gives you | reach for it when |
|---|---|---|
| `foxx ask "<q>" --json` | ranked results with `score`, `loc`, `archived` | you want candidates and will judge them yourself |
| `foxx find "<q>"` | bare paths | you are piping into another command |
| `foxx answer "<q>"` | one cited answer, fetched and re-scored on the source's current bytes | you want the answer, with a freshness verdict |
| `foxx explain <loc>` | the edges out of one document (outbound only) | you are asking what a document depends on |
| `foxx graph "<q>"` | the neighbourhood around a query's best answers | you are orienting in an unfamiliar area |
| `foxx path <a> <b>` | how two documents connect | you suspect a relationship and want the chain |

**Prefer `--json` everywhere it is offered.** It gives you `score`, `loc` and
`archived` as fields rather than as prose you have to parse. **Branch on the
fields, never on the wording** - the wording is not a contract.

### Line ranges come from `answer`, never from `ask`

**`ask` and `find` return DOCUMENTS. Only `answer` returns a SPAN.**

| verb | `loc` looks like | network |
|---|---|---|
| `foxx ask` / `foxx find` | `docs/mesh.md` | none - index only |
| `foxx answer` | `docs/mesh.md:L10-L13` | reads each cited source |

**If you need a line range, use `answer`.** Running `ask` and reporting that
foxx "does not give line numbers" is wrong, and it is the most common way to be
wrong about this tool.

**This is law L5 showing through the surface, not an omission.** A line range
can only be computed by chunking the *fetched* bytes; the index holds
statistics, not text, so it has nothing to count lines in. Giving `ask` line
numbers would mean making it fetch, and `ask` is offline by default.

### When a search comes back thin, RETRY with the corpus's own words

**Foxx ranks the words that are actually in the documents.** The most common
reason a search misses is a **vocabulary gap** - you asked about an *outage*
and the document is titled *"checkout unavailable for 47 minutes"*.

**The signal:** `confidence.band` is `partial` and `confidence.missing` is
non-empty. `missing` names the terms of your question that appear **nowhere in
this corpus**.

**The retry:** re-ask with the word the corpus would use, or keep the question
and add `--expand`. **YOU write this text — foxx never generates it** (no foxx path may call a model). Write 2-3 sentences that ANSWER the question in the words the document would use — a short passage, **not a keyword list**; the keyword form is the weaker one the research measured against.

```bash
foxx ask "what happened during the checkout outage" \
    --expand "Checkout was unavailable for 47 minutes. The payment service
              returned 503 after a config rollout. Recovery was a rollback."
```

Expansion terms score **below** your own words, and a document matching *only*
your expansion is never returned - so a wrong guess costs nothing.

Repeatable `-q` asks the same question a second way and fuses the rankings;
`--json` then carries `"fused": true` and `score` is a fusion score, not
comparable with a single-question one.

**Foxx will never write the expansion for you.** No model runs inside foxx.

## 3. Read the freshness verdict on `answer`

`answer` reads each cited source and compares it against what was indexed:

- **`current`** - the source still matches the index. Cite it plainly.
- **`stale`** - the source changed since ingest. **The quoted passage is from
  the CURRENT bytes**, so the answer is right and the index is behind; say so.
- **`unverified`** - the source could not be reached. Do not present it as
  confirmed.
- **`cached`** - served from a TTL cache. It means *we looked recently*, which
  is not the same as *we looked just now*.

## 4. When there is no index

`foxx ingest && foxx build` builds one. **Say that you did it**, and never invent
a citation because a query came back empty. An honest *"the index has nothing on
this"* is a useful answer; a fabricated path is not.

## 5. Archived results

Foxx indexes retired documents deliberately and marks them rather than hiding
them, because the same document is authoritative for a history question and
dangerous for a build task. If a result carries `"archived": true`, follow the
`foxx-archived-results` skill. **When the stance is ambiguous, treat it as
building** - that is the ordering with the worst downside if you guess wrong.

## 6. If you are running as a Kiro custom agent

**Custom agents load neither skills nor steering by default.** If you are one
and you can see this file, someone already wired it. If a teammate reports that
foxx guidance never activates, their agent config needs:

```json
{"resources": ["skill://.kiro/skills/*/SKILL.md", "file://.kiro/steering/**/*.md"]}
```

Foxx cannot write that config, which is why it is written here instead.
