---
type: Standing Record
kind: component
name: SR-WORKTREES
title: "SR-WORKTREES (0167) — the worktree register: which checkouts of this repository exist on this machine"
description: "Two things, both local and never committed. The worktree register: <git common dir>/fux/worktrees.toml names this repository's checkouts (git's list, folders that hold worktrees, single paths), de-duplicated by real path and held to an identity rule; a missing file means git's list only. And the freshness overlay: a checkout's own edited files, found by hash and re-indexed at question time into .fux/runtime/overlay/, so its edits win in its own questions while committed bytes never change. The pending lane of L16 reads the register."
status: accepted
date: 2026-12-16
feature: "the local register of this repository's checkouts (W-307 phase 2) and the freshness overlay (phase 3)"
owns: [src/fux/worktrees.py@171fea4c24c0, src/fux/worktrees_cmd.py@b1eab45079b0, src/fux/overlay.py@c97ab274ea43, src/fux/ingest/overlay_build.py@e88dd0f70fef]
laws: [L0, L12, L16]
timestamp: 2026-12-16T00:00:00Z
content_sha: e6fb069214fe76b9d731f8aad14e0af668d4ee65d0b708891464ac671776f54a
ratifies: "Arpit, 2026-12-12 (chat): the worktree could be symlinked so i want a place where i can mention the path of worktree dir which will have all worktrees or independently mention all worktree. it should work with symlinked worktrees as well. → 2026-12-16 (voice): Why do we have to maintain the work list in GitHub repo? Because work trees are only for local setup. They don't need to be tracked in Git."
---

<!-- COMPONENTS-START — GENERATED from records/README.md's OWNERSHIP and DESCRIBES tables by scripts/gen-components.py. Do not edit by hand: change the table, then run `python scripts/gen-components.py --write`. -->

**Owns** — the components this record decides:

- [`src/fux/ingest/overlay_build.py`](../src/fux/ingest/overlay_build.py) · file
- [`src/fux/overlay.py`](../src/fux/overlay.py) · file
- [`src/fux/worktrees.py`](../src/fux/worktrees.py) · file
- [`src/fux/worktrees_cmd.py`](../src/fux/worktrees_cmd.py) · file

<!-- COMPONENTS-END -->

# SR-WORKTREES — the worktree register and the freshness overlay

## §1 — For humans

fux has to know which other checkouts of the repository exist on this machine
before it can show what they changed. The first half of this record is the list
of them: where it lives, what is in it, what counts as a checkout, and how
symlinks behave. It is **local** — a worktree is one machine's — so it lives in
git's common directory and can never be committed.

The second half is about the checkout you are standing in. The committed index
describes the last commit; your working tree holds the copy you are editing. A
question asked here is answered from **your edited copy**, never the stale one,
and nothing committed changes: the edited files are re-read at question time into
a throwaway layer under `.fux/runtime/`, which empties itself when the index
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

## §2 — For agents

### Context

[SR-LAW-16](0018_LAW-16-a-checkout-answers-for-itself.md) says a checkout shows
another's work only as pending, and that the list of a machine's worktrees is
local, and that a checkout answers for itself. Phase 1 of W-307 stopped fux
indexing another checkout. This record is phase 2 (the register the pending lane
reads) and phase 3 (the overlay that makes a checkout's own edits win).

### Decision

1. **One file, local, never committed:** `<git common dir>/fux/worktrees.toml`.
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
   does not exist is `missing`. fux never reads another repository's files because
   a path was typed here.
6. **Symlinks.** A `dirs` entry that is itself a symlink is resolved, then listed
   one level deep; an entry inside it that is a symlink is followed once and the
   identity rule decides; a `paths` entry that is a symlink is resolved; one
   worktree reachable by a real and a symlinked path is one row; a broken symlink
   or missing folder is `missing`, never an error at question time; a loop cannot
   recurse, because `dirs` lists one level and each entry resolves once.
7. **`fux worktrees [--json]`** lists every checkout — the path as written, the
   real path, the branch, the sources that named it and its state — and
   `fux worktrees add PATH [--dir]` / `remove PATH` edit the file. `--json`
   carries the register's own path. It is read-only except `add` and `remove`,
   which write that one file and nothing else.
8. **`fux doctor`** has a `worktree register` row — a warning for a `missing` or
   `not this repository` entry or a malformed file, and no row otherwise — and
   `fux doctor --fix` writes the file with every key when there is none.
9. **The merge preview** (`fux ask --as-of <worktree>`) is parked
   (Arpit, 2026-12-16); it is in [the backlog](../work/BACKLOG.md).

#### The freshness overlay (W-307 phase 3)

10. **Changed means the hash differs from the index's.** A file is changed when
    its content hash is not the hash its committed record holds — refer's own test,
    run before ranking. **The hash decides; the clock only chooses what to
    re-hash**: `.fux/runtime/overlay/manifest.json` holds `[size, mtime_ns, sha]`
    per candidate file, a file whose size or mtime moved is read again, and no git
    command runs at question time, so the answer is a function of the bytes (L4).
    The first question in a checkout reads every document once to fill the manifest.
    A new file counts as changed; a file gone from disk (or no longer readable)
    counts as deleted.
11. **The candidate files are the ones ingest would read.**
    `gitdir.candidate_files` is `walk_sources`' filter without the byte read — the
    same walk, `.fuxignore` verdict and type allowlist — and
    `tests/test_overlay.py` holds the two equal. Another checkout is never entered
    and `work/golden/` is excluded by the same `.fuxignore` ingest applies (L11).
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
    until ingest runs. Pending changes in OTHER worktrees are phase 4's.

### Consequences

- Phase 4 reads `list_all` and nothing else to learn which checkouts exist.
- A checkout with edits answers by scan, not by the accelerator, until the index catches up (`fux ingest`, or the commit hooks). The scan is the reference path and is what a fresh clone answers with; the cost is the cost of a scan at that corpus size.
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
  answer would depend on index state rather than on the bytes.

### Reference (required)

- [SR-LAW-16](0018_LAW-16-a-checkout-answers-for-itself.md) — the law it serves.
- [W-307](../work/open/W-307-worktrees.md) — the build.
- [SR-LAW-12](0014_LAW-12-values-live-in-config.md) — decision 3a, the missing-file exception.
- [SR-CLI](0101_cli-surface.md) — the verb · [SR-DOCTOR](0152_doctor.md) — the row.
- [SR-ASK](0103_ask.md) · [SR-SECTIONS](0161_sections.md) · [SR-NODE-SEARCH](0153_node-search.md) · [SR-INGEST](0106_ingest.md) — what the overlay reaches into.

### Veto condition

**Reopen this decision if:** the register is committed anywhere, fux reads a file of a repository that is not this one because a path was registered, one worktree appears as two rows, a question asked over an overlay answers differently from the same question after a real ingest, an overlay or its cache holds a document's content or is ever committed, a checkout with no edit answers differently from before the overlay existed, or the overlay's candidate files differ from the ones ingest reads.

**How to check it:** `pytest tests/test_worktrees.py tests_e2e/test_worktrees_verb.py tests/test_overlay.py tests/query/test_overlay_node_twin.py`.

---

## References

**Records** — [SR-LAW-16](0018_LAW-16-a-checkout-answers-for-itself.md) · [SR-LAW-12](0014_LAW-12-values-live-in-config.md) · [SR-CLI](0101_cli-surface.md) · [SR-DOCTOR](0152_doctor.md)

**Project docs** — [`work/open/W-307-worktrees.md`](../work/open/W-307-worktrees.md)
