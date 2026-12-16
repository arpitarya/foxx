---
type: Standing Record
kind: component
name: SR-WORKTREES
title: "SR-WORKTREES (0167) — the worktree register: which checkouts of this repository exist on this machine"
description: "A local, never-committed register of this repository's checkouts, kept at <git common dir>/fux/worktrees.toml: git's own worktree list, folders that hold worktrees, and single paths, de-duplicated by real path and held to an identity rule. A missing file means git's list only; fux worktrees lists and edits it; fux doctor --fix writes it. The register is what the freshness overlay and the pending lane of L16 read."
status: accepted
date: 2026-12-16
feature: "the local register of this repository's checkouts (W-307 phase 2)"
owns: [src/fux/worktrees.py@171fea4c24c0, src/fux/worktrees_cmd.py@b1eab45079b0]
laws: [L0, L12, L16]
timestamp: 2026-12-16T00:00:00Z
content_sha: a8fdda1fd7876591eef5dc007c5b0fac932015ab2fea090c61725e4719ba78fb
ratifies: "Arpit, 2026-12-12 (chat): the worktree could be symlinked so i want a place where i can mention the path of worktree dir which will have all worktrees or independently mention all worktree. it should work with symlinked worktrees as well. → 2026-12-16 (voice): Why do we have to maintain the work list in GitHub repo? Because work trees are only for local setup. They don't need to be tracked in Git."
---

<!-- COMPONENTS-START — GENERATED from records/README.md's OWNERSHIP and DESCRIBES tables by scripts/gen-components.py. Do not edit by hand: change the table, then run `python scripts/gen-components.py --write`. -->

**Owns** — the components this record decides:

- [`src/fux/worktrees.py`](../src/fux/worktrees.py) · file
- [`src/fux/worktrees_cmd.py`](../src/fux/worktrees_cmd.py) · file

<!-- COMPONENTS-END -->

# SR-WORKTREES — the worktree register

## §1 — For humans

fux has to know which other checkouts of the repository exist on this machine
before it can show what they changed. This record is the list of them: where it
lives, what is in it, what counts as a checkout, and how symlinks behave. It is
**local** — a worktree is one machine's — so it lives in git's common directory
and can never be committed.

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

## §2 — For agents

### Context

[SR-LAW-16](0018_LAW-16-a-checkout-answers-for-itself.md) says a checkout shows
another's work only as pending, and that the list of a machine's worktrees is
local. Phase 1 of W-307 stopped fux indexing another checkout. This record is
phase 2: the register the later phases read.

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

### Consequences

- Phases 3 and 4 read `list_all` and nothing else to learn which checkouts exist.
- A repository with no worktrees behaves exactly as before: `discover` yields
  the main checkout, and nothing else is read.

### Alternatives considered

- **A committed register** — refused by Arpit: worktrees are one machine's.
- **`git worktree list` at question time** — refused: a git command per
  question; the files git writes are plain text.
- **A shipped default for `dirs`** — refused: it would hard-code one person's
  folder convention.

### Reference (required)

- [SR-LAW-16](0018_LAW-16-a-checkout-answers-for-itself.md) — the law it serves.
- [W-307](../work/open/W-307-worktrees.md) — the build.
- [SR-LAW-12](0014_LAW-12-values-live-in-config.md) — decision 3a, the missing-file exception.
- [SR-CLI](0101_cli-surface.md) — the verb · [SR-DOCTOR](0152_doctor.md) — the row.

### Veto condition

**Reopen this decision if:** the register is committed anywhere, fux reads a file of a repository that is not this one because a path was registered, or one worktree appears as two rows.

**How to check it:** `pytest tests/test_worktrees.py tests_e2e/test_worktrees_verb.py`.

---

## References

**Records** — [SR-LAW-16](0018_LAW-16-a-checkout-answers-for-itself.md) · [SR-LAW-12](0014_LAW-12-values-live-in-config.md) · [SR-CLI](0101_cli-surface.md) · [SR-DOCTOR](0152_doctor.md)

**Project docs** — [`work/open/W-307-worktrees.md`](../work/open/W-307-worktrees.md)
