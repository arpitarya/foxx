---
type: Standing Record
kind: component
name: SR-WORKTREES
title: "SR-WORKTREES (0167) — the worktree register: which checkouts of this repository exist on this machine"
description: "Two things, both local and never committed. The worktree register: <git common dir>/foxx/worktrees.toml names this repository's checkouts (git's list, folders that hold worktrees, single paths), de-duplicated by real path and held to an identity rule; a missing file means git's list only. And the freshness overlay: a checkout's own edited files, found by hash and re-indexed at question time into .foxx/runtime/overlay/, so its edits win in its own questions while committed bytes never change. And the pending lane: what OTHER registered worktrees have changed, found by the same hash test over their files, shown beside the answer in a lane of its own and never inside the ranking."
status: accepted
date: 2026-12-16
feature: "the local register of this repository's checkouts (W-307 phase 2), the freshness overlay (phase 3) and the pending lane (phase 4)"
owns: [src/foxx/worktrees.py@5499ae7cc883, src/foxx/worktrees_cmd.py@8e38d830acf6, src/foxx/overlay.py@a991633a5217, src/foxx/pending.py@506b13dd5fb5, src/foxx/ingest/overlay_build.py@e88dd0f70fef]
laws: [L0, L12, L16]
timestamp: 2026-12-16T00:00:00Z
content_sha: 2a9f4c12e58118ce84f595bac7916c2072d64a57ae7974ddd82f8a5325a95bb2
ratifies: "Arpit, 2026-12-12 (chat): the worktree could be symlinked so i want a place where i can mention the path of worktree dir which will have all worktrees or independently mention all worktree. it should work with symlinked worktrees as well. → 2026-12-16 (voice): Why do we have to maintain the work list in GitHub repo? Because work trees are only for local setup. They don't need to be tracked in Git."
---

<!-- COMPONENTS-START — GENERATED from records/README.md's OWNERSHIP and DESCRIBES tables by scripts/gen-components.py. Do not edit by hand: change the table, then run `python scripts/gen-components.py --write`. -->

**Owns** — the components this record decides:

- [`src/foxx/ingest/overlay_build.py`](../src/foxx/ingest/overlay_build.py) · file
- [`src/foxx/overlay.py`](../src/foxx/overlay.py) · file
- [`src/foxx/pending.py`](../src/foxx/pending.py) · file
- [`src/foxx/worktrees.py`](../src/foxx/worktrees.py) · file
- [`src/foxx/worktrees_cmd.py`](../src/foxx/worktrees_cmd.py) · file

<!-- COMPONENTS-END -->

# SR-WORKTREES — the worktree register, the freshness overlay and the pending lane

## §1 — For humans

foxx has to know which other checkouts of the repository exist on this machine
before it can show what they changed. The first half of this record is the list
of them: where it lives, what is in it, what counts as a checkout, and how
symlinks behave. It is **local** — a worktree is one machine's — so it lives in
git's common directory and can never be committed.

The second half is about the checkout you are standing in. The committed index
describes the last commit; your working tree holds the copy you are editing. A
question asked here is answered from **your edited copy**, never the stale one,
and nothing committed changes: the edited files are re-read at question time into
a throwaway layer under `.foxx/runtime/`, which empties itself when the index
catches up.

```mermaid
flowchart LR
    G["git's list<br/>(common dir / worktrees)"] --> U["union"]
    D["dirs — folders that hold worktrees<br/>(listed one level deep)"] --> U
    P["paths — single worktrees"] --> U
    U --> R["one row per REAL path"]
    R --> I{"identity: this repository?"}
    I -->|yes| OK["ok · branch"]
    I -->|no| F["not this repository"]
    I -->|gone| M["missing"]
```

<details>
<summary><b>ASCII twin</b></summary>

```text
  git's list + dirs (one level) + paths  -->  one row per real path  -->  ok · missing · not this repository
```

</details>

```mermaid
flowchart LR
    F["files on disk"] -->|stat: size, mtime| M["manifest"]
    M -->|moved? re-hash| H["sha per file"]
    I["committed index: sha per file"] --> D{"differs?"}
    H --> D
    D -->|no| N["no overlay - the old path, byte for byte"]
    D -->|yes| B["overlay: the record ingest would write"]
    B --> S["scan: committed lines minus replaced, plus overlay lines"]
```

<details>
<summary><b>ASCII twin</b></summary>

```text
  disk --stat--> manifest --moved?--> hash ; hash vs index hash --same--> nothing changes
                                                            \--differs--> overlay record --> scan folds it in
```

</details>

The third half is everyone else's work. Ask from main and a document a worktree
has changed — committed on its branch or not — shows up under the answer, labelled
*pending*, with the lines that changed and the result it would replace. It is a
lane of its own: the answer above it is the answer main would have given if the
lane did not exist, and nothing pending is ever offered as the current one.

```mermaid
flowchart LR
    A["this checkout's answer<br/>(final, unchanged)"] --> OUT["results"]
    W["each OTHER worktree:<br/>files whose hash differs<br/>from this index"] --> G{"changed docs carry<br/>a query word?"}
    G -->|no| X["not scored"]
    G -->|yes| S["ask again over this view<br/>+ that worktree's records"]
    S --> L["pending lane:<br/>rank if merged, replaces, changed lines, clash"]
    OUT --- L
```

<details>
<summary><b>ASCII twin</b></summary>

```text
  answer (final) ------------------------------> results
  other worktrees --hash differs--> query word? --yes--> ask again with their records laid over
                                                  \--no--> skipped
                                                          --> pending lane, beside the results, never in them
```

</details>

## §2 — For agents

### Context

[SR-LAW-16](0018_LAW-16-a-checkout-answers-for-itself.md) says a checkout shows
another's work only as pending, and that the list of a machine's worktrees is
local, and that a checkout answers for itself. Phase 1 of W-307 stopped foxx
indexing another checkout. This record is phase 2 (the register the pending lane
reads) and phase 3 (the overlay that makes a checkout's own edits win).

### Decision

1. **One file, local, never committed:** `<git common dir>/foxx/worktrees.toml`.
   The common dir is found by reading the checkout's `.git` pointer and its
   gitdir's `commondir` file — no git command — so every worktree reads the same
   copy. Nothing in it can be committed.
2. **The keys** (`[worktrees]`, closed): `discover` (bool — use git's own list
   of linked worktrees), `dirs` (folders that hold worktrees — every checkout
   directly inside one counts) and `paths` (single worktrees). Relative entries
   are relative to the main checkout; `~` expands. **Nothing is shipped as a
   value**: `.claude/worktrees` is one person's convention, so it is an entry a
   person writes.
3. **The sources add up** and are de-duplicated by **real path**; a row carries
   every source that named it. What the user sees is the path they wrote; what is
   compared is the real path.
4. **A missing file means git's own list only** — `discover` on, no `dirs`, no
   `paths` — a stated exception to
   [L12](0014_LAW-12-values-live-in-config.md) decision 3a, because the file
   never arrives with a clone. **A file that exists with a key missing, an
   unknown key or a wrong type is a hard stop** naming the file and the key.
5. **The identity rule.** A candidate is accepted only if it is the main
   checkout or its `.git` leads, through `gitdir:` and `commondir`, to THIS
   repository's common dir. Anything else is `not this repository`; a path that
   does not exist is `missing`. foxx never reads another repository's files because
   a path was typed here.
6. **Symlinks.** A `dirs` entry that is itself a symlink is resolved, then listed
   one level deep; an entry inside it that is a symlink is followed once and the
   identity rule decides; a `paths` entry that is a symlink is resolved; one
   worktree reachable by a real and a symlinked path is one row; a broken symlink
   or missing folder is `missing`, never an error at question time; a loop cannot
   recurse, because `dirs` lists one level and each entry resolves once.
7. **`foxx worktrees [--json]`** lists every checkout — the path as written, the
   real path, the branch, the sources that named it and its state — and
   `foxx worktrees add PATH [--dir]` / `remove PATH` edit the file. `--json`
   carries the register's own path. It is read-only except `add` and `remove`,
   which write that one file and nothing else.
8. **`foxx doctor`** has a `worktree register` row — a warning for a `missing` or
   `not this repository` entry or a malformed file, and no row otherwise — and
   `foxx doctor --fix` writes the file with every key when there is none.
9. **The merge preview** (`foxx ask --as-of <worktree>`) is parked
   (Arpit, 2026-12-16); it is in [the backlog](../work/BACKLOG.md).

#### The freshness overlay (W-307 phase 3)

10. **Changed means the hash differs from the index's.** A file is changed when
    its content hash is not the hash its committed record holds — refer's own test,
    run before ranking. **The hash decides; the clock only chooses what to
    re-hash**: `.foxx/runtime/overlay/manifest.json` holds `[size, mtime_ns, sha]`
    per candidate file, a file whose size or mtime moved is read again, and no git
    command runs at question time, so the answer is a function of the bytes (L4).
    The first question in a checkout reads every document once to fill the manifest.
    A new file counts as changed; a file gone from disk (or no longer readable)
    counts as deleted.
11. **The candidate files are the ones ingest would read.**
    `gitdir.candidate_files` is `walk_sources`' filter without the byte read — the
    same walk, `.foxxignore` verdict and type allowlist — and
    `tests/test_overlay.py` holds the two equal. Another checkout is never entered
    and `work/golden/` is excluded by the same `.foxxignore` ingest applies (L11).
12. **An overlay record is the record a fresh ingest would write.**
    `ingest/overlay_build.py` builds it by the calls `run()` makes — `parse_document`,
    redaction, `extract_fields`, hashing, `edges.resolve` — and carries `ver`+1,
    `superseded` and `mtime` from the committed record. `tests/test_overlay.py`
    asserts a question over an overlay answers exactly as the same question after a
    real ingest of the edited tree: same documents, order and scores, with the anchor
    field and the section plane on. Records are cached in `built.json` under a key
    of everything that decides them (the index, the changed files' hashes, the
    config, PII rules, identifier families and decoder bindings).
13. **It folds in at read time, in the one scan loop.** `scan._segment_lines`
    yields the committed lines **minus** the ids the overlay replaces or deletes,
    **plus** the overlay's own lines; one loop body therefore counts `n`, the field
    totals, `df` and the anchor lengths over the edited corpus. While an overlay
    exists **the scan answers and the accelerator is skipped** (its postings are
    baked from committed bytes; W-306 set the precedent), so scan = accelerator and
    neither can drift. Titles, hashes, headings and the pin read the same overlay
    (`overlay.record_for` / `read_index`), so no surface shows what ranking did not
    use. **Committed bytes never change**; the overlay holds index terms, hashes and
    titles, never content (L3); with no edit `current` returns `None` and every code
    path is the one that ran before (gate G0). It applies in every checkout, main
    included (Arpit, 2026-12-16).
14. **A reader that cannot build says so.** `overlay.py` is the reader layer; the
    builder is the writer layer. Where the writer is not installed — and in Node,
    which cannot extract — a cache whose state matches the edited files is read and
    folded; otherwise one line on stderr says N edited files are not in the overlay
    and the answer comes from the committed index. Node also sees only files the
    manifest Python last wrote names: **a file created since Python's last walk is
    not seen by Node until a Python question has run.** Stated here, not hidden.
15. **What the overlay does not do:** the mined-expansion table (`[ranking]
    mined_weight`, default off) and the committed graph plane still read the
    committed index; another document's edge TO an edited one is not re-derived
    until ingest runs. Pending changes in OTHER worktrees are 16–23's.

16. **The pending lane is a separate lane, in three places.** `ask --json` gains a
    `pending` key **only when something is pending** (absent means nothing is
    pending or `--no-pending` — never a claim about the answer); `ask`'s text prints
    an indented block under `related`; `foxx_search` carries `pending` always, as an
    array (a tool call cannot pass a flag). **It is never merged into `results`.**
    The ranking, the band and the receipt describe the real answer only, and are
    byte-identical with and without the lane (gate G0): the lane is computed after
    the answer is final and only reads it. `foxx lexical` (the frozen baseline) and
    `foxx find` (the piping verb) show none; `--no-pending` turns it off for one
    question on `ask`; it is on by default (Arpit, 2026-12-16).
17. **A pending change is a file in another registered worktree whose bytes differ
    from this checkout's indexed copy** — committed on that worktree's branch or
    not. It is found with decision 10's machinery run over the OTHER worktree's
    files (`overlay.compute`), its manifest and records cached under **this**
    checkout's `.foxx/runtime/overlay/pending/<key>/` — not with git. The choice is
    the filed measurement `work/regression/2026-12-17-w307-step-4-0-pending-lane-latency/`:
    23 ms added for six worktrees of 2 500 documents against 100–234 ms for
    `git diff`, and six threads were slower than none. A file the other worktree
    LACKS is not something it changed (a worktree on an older branch lacks files
    this one has), so deletions are not entries.
18. **An entry is scored by asking again**, over this checkout's view with that
    worktree's records laid over it (`Overlay.merged`, the same scan and weights),
    and is a document of that worktree that lands in the top results there. Only a
    worktree whose changed documents carry a query word is scored at all. The
    entry carries `rank_if_merged` and `replaces` — the same document's place in
    the real results, `null` when the real results do not hold it.
19. **The entry's shape** is closed: `doc`, `loc`, `title`, `label`, `worktree`,
    `branch`, `item`, `status`, `rank_if_merged`, `replaces`, `clash`, `change`; at
    most five per lane. `label` is `pending` for another worktree and `main` for the
    main checkout seen from a linked worktree — rendered "main says this", not
    "main still says", because main may be older or newer than this branch and foxx
    cannot tell which. `change` is the lines the other copy lacks (`-`) and adds
    (`+`), a multiset difference — the same lines in another order are not a
    change — those naming a query word first, at most six, 120 columns; a document
    this checkout lacks says so. `clash` names every other worktree whose copy of
    the same document differs from this entry's; two with identical bytes do not
    clash. `item` and `status` come from lockmaster's
    `<common dir>/lockmaster/changes/*.json` when it exists (read-only, optional;
    a malformed file is skipped) and are `null` otherwise.
20. **An entry clears itself** when this checkout's indexed hash equals the pending
    copy's (decision 17's comparison is the index's). A cache for a checkout that
    is no longer registered is deleted at the next question.
21. **Off documents and the ignore file stay in force.** The lane ranks through
    the same weighting, so a document turned off for the asker (L15) is not in it;
    the other worktree's walk applies that worktree's own `.foxxignore` exactly as
    ingest does, so `work/golden/` is never listed or read (L11).
22. **The Node reader reads the lane, narrowed.** `node/src/pending.mjs` reads the
    `who.json` and caches Python's lane left, re-verifies them against this
    checkout's index (stat, re-hash what moved) and scores with the same scan. It
    has no register and cannot build a record, so it shows the worktrees Python's
    last question found: **a worktree Python has not seen, or a file created in one
    since, is not shown until a Python question has run** — silently, never a
    guess. `tests/query/test_pending_node_twin.py` holds the entries equal.
23. **Stated limits.** (a) A worktree on an older branch differs from this
    checkout in every document this checkout has changed since, and the lane cannot
    tell who moved: those show as pending, and the `branch` and `worktree` on each
    entry are how a reader judges. The lane is gated by query words, which keeps
    that quiet in practice, and `foxx doctor` does not yet list stale worktrees.
    (b) The latency bar was measured at 15 001 files over six worktrees; a corpus
    of 10 000 documents per worktree extrapolates to about 90 ms and **is not
    measured** (SR-WORK-SCALE). (c) `foxx answer`, `foxx serve` and the Node
    `explain` show no lane: `answer` cites one passage as the current answer, and
    nothing pending is ever presented as that.

### Consequences

- The lane reads `list_all` and nothing else to learn which checkouts exist.
- A question asked in a repository with other worktrees reads each one's manifest (a stat per file) and, for the ones that changed a query word, scans once more: the bar is 50 ms added for six worktrees on the lane's own finding step, measured at 23 ms, and the extra scan is paid only where an entry could exist.
- `.foxx/runtime/overlay/pending/` is derived and gitignored with the rest of `.foxx/runtime/`; it holds index terms, hashes and titles, never content (L3).
- A checkout with edits answers by scan, not by the accelerator, until the index catches up (`foxx ingest`, or the commit hooks). The scan is the reference path and is what a fresh clone answers with; the cost is the cost of a scan at that corpus size.
- The first question after a clone or a long absence hashes every document once (measured at 8.8 s for 2 346 files / 282 MB in W-307's evidence); later questions stat them.
- A repository with no worktrees behaves exactly as before: `discover` yields
  the main checkout, and nothing else is read.

### Alternatives considered

- **A committed register** — refused by Arpit: worktrees are one machine's.
- **`git worktree list` at question time** — refused: a git command per
  question; the files git writes are plain text.
- **A shipped default for `dirs`** — refused: it would hard-code one person's
  folder convention.
- **Re-ingesting on every question** — refused by Arpit (2026-12-10): an agent works
  five or six worktrees in parallel.
- **Folding the overlay into the accelerator** — refused: the postings and the
  stats plane are baked from committed bytes, so a fold there ships scan/fast drift
  (the W-168 step 1 lesson). The scan is the definition; it answers while an overlay
  exists.
- **Asking git for what changed** — refused: a git command per question, and the
  answer would depend on index state rather than on the bytes. For the pending lane it was measured (100–234 ms for six worktrees against 23 ms) and lost.
- **Mixing pending documents into the results** — refused by SR-LAW-16: a document nobody has merged is not this checkout's answer.
- **Parallel hashing of the other worktrees** — measured and refused: six threads took 58 ms against 23 ms sequential.
- **lockmaster's claimed paths as the source** — measured 0 ms but refused as the source: it exists only where lockmaster is in use, covers claims rather than changes, and misses an unclaimed edit. It enriches entries (decision 19) and nothing else.

### Reference (required)

- [SR-LAW-16](0018_LAW-16-a-checkout-answers-for-itself.md) — the law it serves.
- [W-307](../archive/open/W-307-worktrees.md) — the build.
- [SR-LAW-12](0014_LAW-12-values-live-in-config.md) — decision 3a, the missing-file exception.
- [SR-CLI](0101_cli-surface.md) — the verb · [SR-DOCTOR](0152_doctor.md) — the row.
- [SR-ASK](0103_ask.md) · [SR-SECTIONS](0161_sections.md) · [SR-NODE-SEARCH](0153_node-search.md) · [SR-INGEST](0106_ingest.md) — what the overlay reaches into.

### Veto condition

**Reopen this decision if:** the register is committed anywhere, foxx reads a file of a repository that is not this one because a path was registered, one worktree appears as two rows, a question asked over an overlay answers differently from the same question after a real ingest, an overlay or its cache holds a document's content or is ever committed, a checkout with no edit answers differently from before the overlay existed, or the overlay's candidate files differ from the ones ingest reads, a pending document appears among `results` or moves one, the lane shows a document turned off or one under `.foxxignore`, or an entry survives its change landing.

**How to check it:** `pytest tests/test_worktrees.py tests_e2e/test_worktrees_verb.py tests/test_overlay.py tests/query/test_overlay_node_twin.py tests/test_pending.py tests/query/test_pending_node_twin.py tests_e2e/test_pending_lane_cli.py`.

---

## References

**Records** — [SR-LAW-16](0018_LAW-16-a-checkout-answers-for-itself.md) · [SR-LAW-12](0014_LAW-12-values-live-in-config.md) · [SR-CLI](0101_cli-surface.md) · [SR-DOCTOR](0152_doctor.md)

**Project docs** — [`archive/open/W-307-worktrees.md`](../archive/open/W-307-worktrees.md)
