---
type: Handoff
name: W-307
description: "Arpit, 2026-12-10 and 2026-12-12 (voice, then chat): foxx works properly across git worktrees — no document indexed twice, a worktree's own edits win in its own questions, main shows unmerged worktree changes beside its own answer, and the worktrees are declared in one config place that works with symlinks."
item: W-307
filed: 2026-12-12
filed_by: "Arpit (Claude Code, Fable 5.2)"
updated: 2026-12-19
updated_by: "Claude Code (Opus 5.5)"
ball: agent
---

# W-307 — foxx across worktrees: one index per checkout, edits win, pending changes shown

## At a glance

| step | what we do | what it gives us | state |
|---|---|---|---|
| 0 | Arpit answered all eight questions (below) | every decision made | ✅ |
| 1 | Ingest never walks into another checkout; the hooks install goes where git runs it | no document indexed twice; hooks that fire in a worktree | ✅ 2026-12-16 |
| 2 | One local config file, never committed, names the worktrees — a folder that holds them, or each one by path — and works through symlinks | foxx knows every checkout of this repository | ✅ 2026-12-16 |
| 3 | In any checkout, files edited since the last index are re-read at question time | your own latest edit is the copy that answers | ✅ 2026-12-17 (Python; Node reads the overlay Python built — see SR-WORKTREES d14) |
| 4 | Main (and every checkout) shows what other worktrees have changed, beside its own answer, labelled "not merged" | "Node 18 now, Node 20 pending" | ✅ 2026-12-17 (`ask` and `foxx_search`, Python and Node — see SR-WORKTREES d16–23; `answer`/`serve` show none by decision) |
| 5 | Docs written (README, how-foxx-is-used); the item closed and archived. Node reads what Python's questions left (overlay, pending lane) — no Node register, by decision (SR-WORKTREES d22) | the worktree story is told; records true | ✅ 2026-12-19 (written 2026-12-18 on `lm/W-307-p5`, which never landed; carried onto main after the Foxx rename) |

**Arpit, 2026-12-10 (voice):** *"I work on work trees … there will be two indexes
… How do we make sure that the updated document is the only one that gets
fetched?"* — *"Never walk into another checkout"* (agreed). Re-ingest before
every query: *"I don't think that is possible … an AI agent is working on five,
six work trees in parallel."* — *"I am in the main branch and I ask what is the
latest node version … in the edited one it says node 20 … the answer should be
that it is node 20 but the PR is yet to be merged."* — *"be creative think out of
the box make it unique."*
**Arpit, 2026-12-12 (chat):** *"write a detailed plan and structure in workitem
and once they are built the work item will update and create the SRs. the
worktree could be symlinked so i want a place where i can mention the path of
worktree dir which will have all worktrees or independently mention all
worktree. it should work with symlinked worktrees as well."*

**Phase 3 built 2026-12-17** (Sonnet 5.5 session, by Arpit's *"implement all open items till closure"*): `src/foxx/overlay.py` (reader) + `src/foxx/ingest/overlay_build.py` (writer), the fold in `scan._segment_lines`, the overlay-aware display reads, `node/src/overlay.mjs`, SR-WORKTREES decisions 10–15. **Measured on this repository (2 584 files, Mac):** the first question in a checkout hashes every document once (2.1 s); a warm question with no edit adds ~40 ms (stat of every file; the directory walk is cached and busted by a directory's mtime or a walk input moving). **Two deviations from the plan, both in the record:** Node cannot extract, so it reads the overlay Python built and says so on stderr when it cannot (d14); and the accelerator is skipped while an overlay exists, the W-306 precedent, instead of being folded into.

**Model:** Claude Code, **Opus** for phases 2–4 (a new read-time plane, the shared
read path, the Node twin); **Sonnet** for phase 1. **Ratified — all eight
questions ruled 2026-12-16 — not built.**

## The law

🔴 **These rulings are law [L16](../../records/0018_LAW-16-a-checkout-answers-for-itself.md)**
(SR-LAW-16, Arpit 2026-12-16: *"make sure laws are created"*), and the missing-file
exception is [L12](../../records/0014_LAW-12-values-live-in-config.md) decision
3a — both written 2026-12-16. The law is the normative text; this file is the
build. If the two disagree, the law wins. Each phase drops the law's *"Not built
yet"* note for the part it lands.

## The picture

```text
            shared .git  (git's worktree list · lockmaster's changes)
                 |
   +-------------+--------------+----------------------+
   |                            |                      |
 main checkout             wt-auth (edited)       wt-ui (untouched)
 committed index           committed index        committed index
 pending lane  <---------- overlay: setup.md      no overlay
 "Node 20, not merged"     "Node 20"
```

- **One committed index per checkout**, as today. A question reads only the index
  of the checkout it is asked from. foxx never chooses between indexes.
- **Overlay** (phase 3): that checkout's own changed files, re-indexed at
  question time into `.foxx/runtime/`, never committed.
- **Pending lane** (phase 4): other worktrees' changes, shown beside the
  checkout's own results and always labelled. Main's own top results do not move.

## What was found (evidence, 2026-12-10, `main` at `859b476` / local `6dd49947`)

- **A worktree in a non-dot folder inside the repository is indexed twice** —
  tested: `_candidate_paths` (`acquire/gitdir.py`) returned `docs/a.md` and
  `docs/wt-inside/docs/a.md`. `.git` is skipped only because it is a dot name.
- **`.claude/worktrees/` is safe today** (dot folder). **A symlink inside an
  included folder is not followed** (`os.walk`, `followlinks=False`). **A
  symlink listed in `sources.yaml` is walked.**
- **Bug:** `maintain/hooks.py::_hooks_dir`, run in a linked worktree, resolves to
  `.git/worktrees/<name>/hooks`. Git runs `<common dir>/hooks` (checked with
  `git rev-parse --git-path hooks`).
- **Refer already compares the file on disk with the indexed hash** and labels a
  citation `current` / `stale` / `unverified` — after ranking, so the old copy
  is what ranked.
- **lockmaster rebuilds `.foxx/index` only when a change lands**; foxx's own hooks
  do not run inside its git steps. A lockmaster worktree therefore queries the
  index of its branch point for its whole life.
- **lockmaster records every change** in `.git/lockmaster/changes/*.json`:
  `branch`, `worktree`, `paths`, `item`, `status`.
- **Measured on foxx's own corpus, cloud container** (2 346 files, 282 MB):
  hashing every file 8.8 s · `git status` 20 ms warm, 2.7 s cold · stat of every
  file 13 ms. With six simulated worktrees: reading git's worktree list 1.6 ms ·
  `git status` + `git diff` in each 108 ms warm, 3.3 s cold · size-compare of
  every file 176 ms (and it misses same-size edits).

## Phase 1 — never index another checkout; hooks where git runs them

No ruling owed. Small, deterministic.

1. **The walk skips another checkout.** A directory that holds a `.git` entry
   (file or directory) and is not the root being ingested is not entered. Git
   applies the same rule to nested repositories.
2. **A `sources.yaml` path that resolves (through symlinks) into another
   checkout is skipped**, and the skip report says why
   (`another checkout of this repository`). It is reported on stderr and by
   `foxx doctor`, **never written into `.foxx/.foxxignore`** — that file is
   committed, the worktree is one machine's.
3. **Hooks install into `<common dir>/hooks`**, found by reading the worktree
   gitdir's `commondir` file (no git command), honouring `core.hooksPath` if
   set.
4. Tests: nested worktree (`.git` file), nested clone (`.git` dir), listed
   symlink into a worktree, hooks installed from a linked worktree fire on
   commit (e2e, real git).

Records: SR-INGEST, SR-SOURCES, SR-FOXXIGNORE (the non-write), SR-MAINTENANCE
(hooks path).

## Phase 2 — the worktree register: one place to name them, symlinks included

### The config file — local only, never committed (Q6, ruled 2026-12-16)

**Arpit:** *"Why do we have to maintain the work list in GitHub repo? Because
work trees are only for local setup. They don't need to be tracked in Git."*
One file, per machine, never committed. **Nothing is hard-coded:** `.claude/worktrees`
is one person's convention, so it is an entry a person writes, never a shipped value.

```toml
# <git common dir>/foxx/worktrees.toml      e.g.  .git/foxx/worktrees.toml
[worktrees]
# Use git's own list of linked worktrees (<common dir>/worktrees/).
discover = true

# Folders that HOLD worktrees: every checkout directly inside one counts.
# Relative to the main checkout's root, or absolute, or ~/...
dirs = [
  ".claude/worktrees",
  "~/foxx-worktrees",          # may itself be a symlink
]

# Single worktrees, named one by one.
paths = [
  "../foxx-hotfix",
  "/Volumes/fast/wt-auth",    # may be a symlink to the real checkout
]
```

- **Why inside the git common dir and not `.foxx/config/`:** every worktree is its
  own checkout with its own `.foxx/`, and an ignored file in one checkout does
  not exist in the others. The common dir is the one place **all** worktrees of
  this repository on this machine share, and nothing in it can be committed.
  lockmaster keeps its state the same way (`.git/lockmaster/`).
- **The three sources add up** (git's list ∪ `dirs` ∪ `paths`), then are
  de-duplicated by real path.
- `foxx worktrees add <path>` / `--dir <path>` / `remove` edit the file, so nobody
  has to find it by hand; `foxx worktrees` prints where it is.
- **A missing file means git's own list only (Q8, ruled 2026-12-16)** —
  `discover` on, no `dirs`, no `paths` — stated in SR-WORKTREES as the meaning
  of *absent*, and `foxx doctor --fix` writes the file with every key. This is a
  **stated exception to L12's hard stop**: the file never arrives with a clone,
  so a hard stop would break every fresh one. A file that EXISTS with a key
  missing is still a hard stop.

### What counts as a worktree (the identity rule)

A candidate is accepted **only if it is a checkout of this same repository**:
its `.git` is a file whose `gitdir:` leads to a directory whose `commondir`
resolves to this repository's common git dir — or it is the main checkout
itself. Anything else is refused and reported by `foxx doctor`
(`not a checkout of this repository`). **foxx never reads another repository's
files because a path was typed here.**

### Symlinks — every case, and what happens

| case | behaviour |
|---|---|
| a `dirs` entry is itself a symlink | resolved, then listed one level deep |
| an entry inside a `dirs` folder is a symlink to a worktree | followed once, then the identity rule decides |
| a `paths` entry is a symlink | resolved, then the identity rule decides |
| one worktree reachable by two paths (real and symlinked) | one worktree — identity is the **real path** |
| git recorded the real path, the user typed the symlinked one | same worktree — matched by real path |
| a symlink inside an indexed source folder points at a worktree | never followed by the walk (unchanged) |
| a `sources.yaml` path resolves into another checkout | skipped with the reason (phase 1) |
| a broken symlink, a missing folder | `foxx doctor` warns; questions ignore it; never an error at question time |
| a symlink loop | cannot recurse — `dirs` lists **one level**, each entry resolved once |

**What the user sees is the path they wrote**; what foxx compares is the real
path. Both are in `foxx worktrees --json`.

### A read-only verb

`foxx worktrees [--json]` — every known checkout: the path as written, the real
path, the branch, where foxx learned of it (`git` · `dirs` · `paths` ·
`lockmaster`), and its state (`ok` · `missing` · `not this repository`). It is
how a person or an agent checks the config, and what `foxx doctor` reuses.

Records: **a new record, SR-WORKTREES** (next free engine number — the register,
the identity rule, the symlink table, the verb), plus SR-CLI (the verb), SR-DOCTOR. SR-LAW-12's exception (decision 3a) and SR-LAW-16 are
already written; SR-WORKTREES holds the mechanics and cites them. `.foxx/` gains no file, so SR-DOTFOXX is not touched.

## Phase 3 — your own edits win (the freshness overlay)

1. **Changed = the file's hash differs from the hash its index record holds** —
   refer's existing test, run before ranking instead of after.
2. **Finding candidates cheaply:** a stat manifest in `.foxx/runtime/` (path,
   size, mtime). A file whose size or mtime moved is re-hashed; **the hash
   decides, the clock only chooses what to re-hash**, so the answer is a
   function of the bytes (L4). No git command at question time.
3. **Changed and new files are indexed into `.foxx/runtime/overlay/`**, cached by
   content hash. An overlay record **replaces** the committed record at the same
   location; a deleted file's record is hidden.
4. **Corpus statistics fold at read time**, in the one shared read path — never
   in the accelerator alone (the W-168 step 1 lesson; scan = accelerator = Node).
5. **Committed bytes never change.** The overlay empties itself when the index
   catches up (hashes match again).
6. Applies in every checkout, main included (Q2, ruled 2026-12-16).

Records: SR-WORKTREES (the overlay plane), SR-RUNTIME-MANIFEST / SR-CACHE,
SR-RANKING, SR-T1-ACCELERATOR, SR-REFER (the verdict now agrees with ranking),
SR-NODE-SEARCH.

## Phase 4 — the pending lane: what other worktrees have changed

1. **Step 4.0, measure first (Sonnet, on the Mac):** how to find another
   worktree's changed files within the bar **≤ 50 ms added to a warm question
   with six worktrees**. Candidates, in order: lockmaster's claimed `paths`
   (hash only those) · a per-worktree stat manifest · one `git diff` per
   worktree, cached on its HEAD. The numbers above are the starting evidence.
2. **A pending change = a file in a registered worktree whose bytes differ from
   the asking checkout's indexed copy** — committed on its branch or not.
3. **A separate lane, never mixed into the top results.** The asking checkout's
   ranking is byte-identical with and without pending changes (gate G0).
   Each pending entry is paired with the result it would replace:
   `docs/setup.md — pending in wt-auth (W-901, queued), not merged`.
4. **Show what changed, not the whole file:** the changed lines of the cited
   passage (`Node 18 → Node 20`). Refer already reads both copies.
5. **A fourth citation label, `pending`**, beside `current` / `stale` /
   `unverified`. Nothing pending is ever presented as the current answer.
6. **Clash warning:** two worktrees changing the same document differently are
   both listed, flagged as conflicting.
7. **Entries clear themselves:** once the asking checkout's indexed hash equals
   the pending copy's hash, the change has landed and the entry is gone.
8. **lockmaster is an optional source, never a dependency:** when
   `.git/lockmaster/changes/` exists, entries carry its item id and status; a
   repository without it works from git's list and the config alone.
9. **Inside a worktree** the same lane reports the other direction —
   `main still says Node 18` (Q5, ruled 2026-12-16).
10. **Off documents (W-306) stay off** in the pending lane.

Records: SR-WORKTREES (the lane, the label, the clash rule), SR-ASK, SR-FIND,
SR-REFER, SR-CONFIDENCE (the band ignores the lane), SR-PROVENANCE (the receipt
names the worktrees consulted), SR-MCP, SR-SERVE, SR-NODE-SEARCH.

### Phase 4 — what was built, and what was measured (2026-12-17)

- **Step 4.0:** [the filed run](../regression/2026-12-17-w307-step-4-0-pending-lane-latency/ANALYSIS.md)
  — a per-worktree stat manifest added **23 ms** for six worktrees of 2 500
  documents (15 001 files); `git diff` 100–234 ms; threads slower than none;
  lockmaster's claimed paths 0 ms but not a source of changes. Method A built.
- **Built:** `src/foxx/pending.py` (reader layer), `overlay.compute(root, base=…)`
  generalised from phase 3, `Overlay.merged`, `run_query(overlay_override=)`;
  `ask` (`--json` key `pending`, text block, `--no-pending`) and `foxx_search`
  (`pending`, always an array); `node/src/pending.mjs` reading the caches Python's
  lane leaves. SR-WORKTREES decisions 16–23.
- **By decision, no lane:** `foxx lexical` (frozen), `foxx find` (piping), `foxx
  answer` (cites the current answer; nothing pending is ever that). **Not built:**
  the lane in `foxx serve`, and the `foxx doctor` row for stale worktrees — both in
  [B-276](../BACKLOG.md).
- **Stated limits:** a worktree on an older branch shows every document this
  checkout changed since as differing (the lane cannot tell who moved; gated by
  query words); the latency bar is measured at 15 001 files, a 10 000-document
  corpus per worktree extrapolates to ~90 ms and is not measured.

## Phase 5 — both readers, the docs, the records

- Node twin for the register (the overlay and the lane have theirs, narrowed:
  Node reads what Python's questions left); differential tests hold
  Python = Node = bundle.
- README and `docs/how-foxx-is-used.md`: a worktree story (the Node 18 → 20
  example).
- **Each phase lands its record edits in the same change** (law zero): phase 2
  **creates SR-WORKTREES**; every phase amends the records named under it,
  ticks its row in *At a glance*, and sets `updated` / `updated_by` here.
- `IMPLEMENTATION.md` row per phase; this item archived when phase 5 lands.

## Questions — all ruled by Arpit, 2026-12-16

| # | question | recommended |
|---|---|---|
| ~~Q1~~ | ~~Where may pending changes come from?~~ | ✅ **Ruled: git's worktree list + the config + lockmaster when present.** Not branches without a worktree, not GitHub PRs. Arpit, 2026-12-16 (voice: *"Yes."*) |
| ~~Q2~~ | ~~Does the overlay apply to uncommitted edits in every checkout, main included?~~ | ✅ **Ruled: yes** — one rule everywhere. Arpit, 2026-12-16 (voice: *"Yes."*) |
| ~~Q3~~ | ~~Is the pending lane on by default, or behind `--pending`?~~ | ✅ **Ruled: on by default** whenever something is pending; `--no-pending` turns it off for one question. Arpit, 2026-12-16 (voice: *"Yes."*) |
| ~~Q4~~ | ~~The merge preview (`foxx ask --as-of <worktree>`) — now or parked?~~ | ✅ **Ruled: parked.** Arpit, 2026-12-16 (voice: *"Yep. Park it."*) |
| ~~Q5~~ | ~~Inside a worktree, show `main still says …`?~~ | ✅ **Ruled: yes** — the same lane, pointing the other way. Arpit, 2026-12-16 (voice: *"Go with the recommendation."*) |
| ~~Q6~~ | ~~Committed config, or also a per-machine file?~~ | ✅ **Ruled against the recommendation: ONE file, local only, never committed** — Arpit, 2026-12-16. It lives in the git common dir so every worktree reads the same one |
| ~~Q7~~ | ~~May foxx read `.git/lockmaster/changes/` directly?~~ | ✅ **Ruled: yes, optional and read-only**; without lockmaster everything still works. Arpit, 2026-12-16 (voice: *"Yes."*) |
| ~~Q8~~ | ~~The local config does not arrive with a clone — what does a missing file mean?~~ | ✅ **Ruled: carry on with git's own list only**; `foxx doctor --fix` writes the file. A stated exception to L12's hard stop, for a file that is never shared. Arpit, 2026-12-16 (voice: *"I would go with the recommendation."*) |

## Definition of done

1. A nested or symlinked worktree is never indexed by another checkout; the skip
   is reported and never committed.
2. `foxx hooks install` from a linked worktree installs hooks that git runs.
3. The local `worktrees.toml` in the git common dir (`discover`, `dirs`, `paths`) is
   read identically from the main checkout and from every linked worktree, parses, refuses bad shapes with
   their line, and every row of the symlink table has a test.
4. `foxx worktrees --json` lists every checkout with both paths, source and state.
5. A file edited and not committed is what ranks and what is cited in that
   checkout; committed bytes are untouched; scan = accelerator = Node.
6. **G0:** with no worktree and no edit, every output is byte-identical to
   before.
7. From main, a document changed in a worktree appears in the pending lane,
   labelled, with its changed lines; main's own results are unmoved.
8. Two worktrees changing one document are flagged as conflicting.
9. Phase 4's added latency meets the bar measured in step 4.0.
10. SR-WORKTREES exists and every record named above is amended in the change
    that built its phase.

## Key files

`src/foxx/acquire/gitdir.py` (`_candidate_paths`, `walk_sources`) ·
`src/foxx/acquire/sourcesfile.py` · `src/foxx/maintain/hooks.py` (`_hooks_dir`) ·
`src/foxx/config.py` (`find_root`) · `src/foxx/configfiles.py`, `src/foxx/setup.py`,
`src/foxx/templates/` (the new config file) · `src/foxx/query/scan.py`, `src/foxx/query/rank.py`,
`src/foxx/derive/accel.py` (the shared read path) · `src/foxx/refer/__init__.py`
(the verdict) · `src/foxx/health.py` (doctor) · `src/foxx/cli.py` (the verb) ·
`node/src/` twins.

## Hazards

- **A fold in the accelerator alone ships scan/fast drift** — the overlay lands
  in the shared read path or not at all.
- **Never write a machine's worktree paths into a committed file** by tool
  (`.foxxignore`, the index, `sources.yaml`).
- **A worktree on another branch can hold very different documents**; the
  identity rule stops a foreign repository, not a far-diverged branch — the
  lane labels the branch so a reader can judge.
- **Stale or abandoned worktrees** would show pending changes for ever:
  `foxx doctor` lists worktrees whose branch is fully merged or untouched for
  long, and SR-WORK-CLEANUP already removes lockmaster's.
- **L3:** the overlay and the pending cache hold index terms, not content, and
  live only in `.foxx/runtime/`.
- **L11:** a registered worktree contains `work/golden/` too. The pending and
  overlay walks apply `.foxxignore` exactly as ingest does, so the key's tree is
  never listed or read.

## Out of scope

- Documents turned off — **W-306**.
- GitHub pull requests and remote branches as a source of pending changes.
- The merge preview (`foxx ask --as-of <worktree>`) — **parked by Arpit,
  2026-12-16.** Phase 2 files its backlog row in the same change that creates
  SR-WORKTREES, because a backlog row has to cite a record.
- Re-ingesting on every question (refused by Arpit, 2026-12-10).
