---
type: Handoff
name: W-306
description: "Arpit, 2026-12-10 (voice, then chat): some documents stay indexed but fux never answers from them — turned off for everyone, or only for some git user emails — and off means off everywhere fux shows a document."
item: W-306
filed: 2026-12-10
filed_by: "Arpit (Claude Code, Opus 5.5)"
updated: 2026-12-16
updated_by: "Arpit (Claude Code, Fable 5.2)"
ball: agent
---

# W-306 — documents turned off: indexed, never shown

## At a glance

| step | what we do | what it gives us | state |
|---|---|---|---|
| 1 | Arpit answered all five questions (links silent, off beats a pin, no email fails closed, the receipt records the email and the rules, one git call held in memory) | every decision made | ✅ |
| 2 | Add an "off" list to the sources file — a plain path is off for everyone; "for" and "unless" take email patterns | one place to turn a document off | ⏳ |
| 3 | Read the asker's git email once per question | the condition the rules test | ⏳ |
| 4 | Drop an off document where scores are worked out, so the next result moves up and nobody else's score moves | ten results, never one from an off document | ⏳ |
| 5 | Hide it from neighbours, pins, citations, the explorer, the MCP and editor tools as well | off means off everywhere | ⏳ |
| 6 | Make Node do exactly the same, and prove both agree | same answer on both readers | ⏳ |
| 7 | Prove nothing changes for a repository with no off list | no surprise for anyone else | ⏳ |
| 8 | `fux doctor` says how many documents are off for you, and which rule did it | you can see why a document is missing | ⏳ |

**Arpit, 2026-12-10 (voice):** *"let's say I want certain documents to be turned
off, and even though they are indexed, but never reply from those."* On a
condition: *"I was thinking maybe based on get user email"* (git `user.email`).
Told it hides rather than locks: *"It can. If you're turning a document off, then
yes."* On where: *"It should go off everywhere."* — *"Perfect. Let's go with
that."* On an off document's links (Q1), asked what Claude suggests and why, he
chose **silent**. — *"The plan looks good. Let's go ahead and create a work item with all
the details that are needed."*

**Model:** Claude Code, **Opus** — it touches the one shared scorer, the
accelerator's skip bound and the Node twin in one change. **Ratified, not built.**

## What is ruled

🔴 **These rulings are law [L15](../../records/0017_LAW-15-off-means-off.md)**
(SR-LAW-15, Arpit 2026-12-16: *"make sure laws are created"*). The law is the
normative text; this file is the build. If the two disagree, the law wins.

- **Off is not exclude.** `.fux/.fuxignore` keeps a file out of the index; an off
  document is **in** the index — its terms, its statistics, its edges — and is
  never shown. Switching one on or off needs no re-ingest.
- **It lives in `.fux/sources.yaml`**, read live at query time by Python and Node,
  exactly as `archived:` already is (`acquire/sourcesfile.py`,
  `node/src/ingest/sourcelist.mjs`). Not `tune.toml`.
- **Conditional on the git user email**, through `for:` and `unless:`.
- **Hidden, not locked.** The file is still in the repository and anyone can
  change their git email. The docs say so in those words; this is never sold as
  access control.
- **Off everywhere** — every surface that shows, cites, pins or links a
  document (list below).
- **Its links go silent (Q1, ruled 2026-12-10).** An off document's out-edges and
  anchor text stop helping the documents they point to; the read-time anchor fold
  skips off sources per question. Accepted cost: a target whose main linker is
  off may drop.
- **Off beats a pin (Q2, ruled 2026-12-16).** A document that is pinned
  (`fux correct --pin`) and off is not shown; `fux doctor` warns about the
  conflict.
- **No git email fails closed (Q3, ruled 2026-12-16).** `for:` rules do not
  match, `unless:` rules do; plain off is unaffected.
- **The receipt records the asker's email and every rule that matched (Q4,
  ruled 2026-12-16)**, so a difference between two people's answers can be
  traced to the restrictions applied to each. `--why` shows the same. ⚠ The
  receipt then holds a personal email: it stays where receipts already live
  (runtime, never committed) and the docs say it is in there.
- **The email is read with `git config user.email` and cached in memory only
  (Q5, ruled 2026-12-16).** Nothing about it is written to disk. One command
  run reads the email once and reuses it for everything in that run. A
  long-running server (`fux serve`, `fux mcp`, `fux lsp`) holds it in memory and
  re-reads it when a git config file it came from changes (size or mtime) or a
  `GIT_CONFIG*` variable is set. Why not disk: the call costs milliseconds, and
  a disk cache is the one that can go stale and show the wrong person's view.
- **Statistics keep counting it.** `N`, `df` and `avg_wlen` include off documents,
  so turning one off moves no other document's score — only membership changes.
  Lucene's deleted-but-not-merged documents behave the same way.

## The shape (a sketch; the builder may refine the spelling, not the meaning)

```yaml
paths:
  include:
    - docs
  off:
    - docs/old-runbook.md              # off for everyone
    - path: docs/drafts
      for:                             # off when the asker's email matches
        - "*@contractor.com"
    - path: docs/internal
      unless:                          # off when it does NOT match
        - "*@ameriprise.com"
urls:
  - url: https://wiki.corp/display/ENG/old-runbook
    fetch: cdp
    decoder: html
    off: true                          # or off_for: / off_unless: block lists
```

- **A path matches as `archived:` does** — exact, or a directory at a `/`
  boundary (`gitdir.is_archived_loc`). A path in `off:` and in no other list is
  still indexed: *a path in any list is indexed*.
- **Email patterns:** whole-string glob, `*` and `?`, case-insensitive.
- **The YAML subset already allows block maps**, so a list item may be a plain
  path or a `path:` map. Flow `[]`/`{}` stays refused; an empty `for:`/`unless:`
  is refused; an unknown key is refused with its line.
- `fux add` / `fux remove` learn the list like any other.

## How it works

1. **Resolve the asker once per process, held in memory:** `git config user.email` from the
   repository root (it honours per-repo config, worktrees and `includeIf`),
   trimmed and lower-cased. Long-running servers (`fux serve`, `fux mcp`,
   `fux lsp`) resolve it per request, not once at start-up.
2. **Resolve the rules into an off set for this asker** — the same inputs give
   the same set, so the answer is a function of the index, `sources.yaml` and the
   email (L4 holds; the record states the third input).
3. **`Weighting` gains the off set** (`query/rank.py`). An off document weighs
   `0`, and `rank()` already keeps only `s > 0` — so it leaves at the **one
   scorer both paths reach**, the next document moves up, and `--top 10` still
   returns ten. `trivial` is false whenever the set is non-empty.
4. 🔴 **The accelerator must not let an off document set `theta`**
   (`derive/accel.py::_kth_score`): *"a candidate `rank()` will DROP may not set
   `theta`"* — the same trap `tests/derive/test_expand_bound.py` caught for
   expansion. Exclude off documents from `guarded`, and prove scan = accelerator.
5. **The confidence band is computed after removal**, so fux never claims
   confidence from a document it will not show.
6. **`--why`** names the rule that turned a document off for this asker.

### Every surface that must honour it ("off everywhere")

`ask` · `find` · `answer` and the refer plane (never fetched, never cited) ·
`fux correct --pin` · graph neighbours / `fux_related` · the explorer's Ask,
Answer, Documents, Words and Index tabs · the MCP tools · `fux lsp` · the
merged query over package segments, for repository documents.

## Questions — all ruled by Arpit (2026-12-10 and 2026-12-16)

| # | question | recommended |
|---|---|---|
| ~~Q1~~ | ~~Do an off document's links and anchor text still help the documents they point to?~~ | ✅ **Ruled silent** by Arpit, 2026-12-10 — see *What is ruled* |
| ~~Q2~~ | ~~A document that is pinned and off — which wins?~~ | ✅ **Ruled: off wins**, and `fux doctor` warns about the conflict — Arpit, 2026-12-16 (*"Perfect, let's go with that."*) |
| ~~Q3~~ | ~~No git email on the machine~~ | ✅ **Ruled: fail closed** — `for:` rules do not match (on), `unless:` rules do (off); plain off is unaffected. Arpit, 2026-12-16 (voice: *"Perfect, let's go with that."*) |
| ~~Q4~~ | ~~What does the provenance receipt record?~~ | ✅ **Ruled against the recommendation: the email AND the rules that matched** — Arpit, 2026-12-16: *"email should also be recorded. so that we can track that … these were the restrictions that were applied to that user hence there is a difference in the answers."* |
| ~~Q5~~ | ~~One `git config` call per question — allowed?~~ | ✅ **Ruled: yes, cached in memory only** — Arpit, 2026-12-16: *"yes but it should go ahead and cache it so it doesn't have to run that command again and again"*, then, offered disk or memory: *"Switch it to memory only."* |

## Definition of done

1. The `off:` list (paths) and `off` / `off_for` / `off_unless` (URLs) parse,
   refuse the bad shapes with their line, and round-trip through `fux add` /
   `fux remove`.
2. An off document never appears on any surface listed above, for an asker the
   rules match; the next result fills its place.
3. **G0:** a repository with no `off:` list ranks **byte-identically** before and
   after — scan, accelerator, Node and the bundle.
4. With an off list, every **other** document's score is byte-identical to the
   no-off run; only membership changes.
5. Scan = accelerator at `top` 1, 5, 10 and 20 with off documents crowding the
   true top `k`.
6. Python and Node resolve the same off set for the same file and email
   (a differential test beside `tests/test_sources_yaml_differential.py`).
7. The email: one git command per process, nothing written to disk; under a
   running server a changed `user.email` (repo, global and an `includeIf` file)
   is seen by the next question.
   `for` / `unless` / no-email matrix covered, in unit and e2e (real CLI, a temp
   repo with its own `git config user.email`).
8. `fux doctor` reports the off count for this asker and each rule that matched.
9. `tune.toml`'s zero-priority refusal points at the right homes (below).
10. README and `docs/how-fux-is-used.md` say plainly: hidden, not locked.

## Records to amend in the same change

[SR-LAW-15](../../records/0017_LAW-15-off-means-off.md) — drop its *"Not built
yet"* notes and point its veto check at the tests this change adds ·

[SR-SOURCES](../../records/0116_url-list.md) (the list, the schema, the third
L4 input) · [SR-RANKING](../../records/0111_ranking.md) (`Weighting`'s off set) ·
[SR-T1-ACCELERATOR](../../records/0110_accelerator.md) (off never sets `theta`) ·
[SR-TUNE](../../records/0135_tuning.md) (*"exclusion has one home"* becomes two
different things: exclude = `.fuxignore`, off = `sources.yaml`) ·
[SR-CONFIDENCE](../../records/0141_confidence.md) (band after removal) ·
[SR-REFER](../../records/0127_refer-plane.md) · [SR-ASK](../../records/0103_ask.md) ·
[SR-FIND](../../records/0104_find.md) · [SR-GRAPH](../../records/0126_graph.md) ·
[SR-PROVENANCE](../../records/0142_provenance.md) (the receipt records the email and the matched rules) ·
[SR-MCP](../../records/0136_mcp.md) · [SR-SERVE](../../records/0158_serve.md) ·
[SR-LSP](../../records/0163_lsp.md) · [SR-NODE-SEARCH](../../records/0153_node-search.md).
[SR-ARCHIVED-CONTENT](../../records/0134_archived-content.md) is the precedent
for a live `sources.yaml` list, cited, not amended.

## Key files

`src/fux/acquire/sourcesfile.py` · `src/fux/constants.toml` (`[sources_file]
path_lists`) · `src/fux/acquire/gitdir.py` (`is_archived_loc`) ·
`src/fux/query/rank.py` (`Weighting`, `rank()`) · `src/fux/derive/accel.py`
(`_kth_score`) · `src/fux/query/__init__.py` (`_apply_pin`, related, band) ·
`src/fux/query/find.py` · `src/fux/query/scan.py` (`_fold_out_edges`) ·
`src/fux/refer/__init__.py` · `src/fux/graph/` · `src/fux/serve/` ·
`src/fux/mcp.py` · `src/fux/lsp.py` · `src/fux/health.py` (doctor) ·
`src/fux/tune.py` (the zero refusal) · `node/src/ingest/sourcelist.mjs` ·
`node/src/query/rank.mjs` and the Node accelerator twin.

## Hazards

- 🔴 **A stale email shows a hidden document, or hides a visible one.** No disk
  cache exists, so the only exposure is a long-running server: a test changes
  `user.email` under a running `fux serve` and asserts the very next question
  sees the new one.

- 🧨 **Found while researching — fix in this change:** `tune.py`'s refusal of
  `[priority] = 0` tells the user to *"prefix the entry with `!` in
  .fux/sources/"*. That file and that syntax were retired by W-294
  (`sources.yaml` refuses `!`). It should name `.fux/.fuxignore` for *never
  indexed* and `off:` in `sources.yaml` for *indexed, never shown*.
- **`--no-archived` is the wrong model to copy.** It filters after the top `k`
  is cut and never refills (`query/find.py::_filtered`), so ten would become
  seven. Off must act inside `rank()`.
- **Agents ask as the person.** An agent in a worktree inherits the user's git
  email, so it sees what that person sees, unless the worktree sets its own.
- **Not access control** — say it in the docs, never imply it.
- **Anything derived at build time must not bake the off set in.** The email can
  change between questions; the off set is per question, the runtime is per
  checkout.
- W-300's hazard travels: an id a package shares with the repository can
  collide in id-keyed post-rank stages.

## Out of scope

- **Worktree freshness** (only the updated copy is fetched) — researched in the
  same session, not filed; its own item when Arpit rules it.
- Real access control or encryption of documents.
- Conditions other than the git user email (branch, environment, per-question
  flags).
- Turning off documents inside pinned **package** segments (`pkg:` locations).

## Evidence

Read in the local checkout at `6dd49947`, 2026-12-10: `rank()` keeps `s > 0`
(`query/rank.py`); `_kth_score`'s drop rule (`derive/accel.py`); the live
`archived:` read on both readers; the zero-priority refusal (`tune.py`). Prior
art: Lucene deleted documents keep counting in statistics until segments merge.

## Outcome (2026-12-16, closed)

Built on every surface except the pending lane (W-307's). Definition of done:
1 parse/refuse/round-trip — `test_off.py`, differential test · 2 every surface —
`ask`/`find`/`answer` (scan and accelerator), pins, graph, MCP, LSP, explorer,
`register`, `inspect`, receipt · 3 G0 — no off list: the weighting and every score
are the ones that shipped (whole suites green) · 4 other scores byte-identical —
`test_off_documents_leave_the_ranking_…` · 5 scan = accelerator at top 1/5/10/20 ·
6 Python = Node — `test_off_node_twin.py`, `test_sources_yaml_differential.py` ·
7 email: one git call, memory only, re-read on change — `test_off.py`,
`tests_e2e/test_off_verb.py` · 8 doctor row `documents off` · 9 tune refusal names
`.fuxignore` and `off:` · 10 README and `docs/how-fux-is-used.md` say *hides, never
locks*.

Deviations worth knowing: the resolver lives in core (`src/fux/off.py`, not
`query/`) because `health`, `register` and `inspect` need it and the layer map
forbids their importing the reader. With any document off and the anchor field on,
`run_query` answers by the scan: the accelerator's anchor plane is aggregated per
target and cannot subtract one linker. A rule carries `for` or `unless`, not both.
`fux register` hides off rows; the committed `REGISTER` keeps them.
