---
type: Standing Record
kind: law
name: SR-LAW-16
title: "SR-LAW-16 (0018) — L16 — a checkout answers for itself; another checkout's work is shown only as pending"
description: "With git worktrees there is one committed index per checkout. A question reads only the index of the checkout it is asked from; foxx never indexes another checkout's files. A checkout's own edited files are re-read at question time, so its latest bytes answer. What another worktree has changed is shown only beside the checkout's own results, labelled not merged. The list of a machine's worktrees is local and never committed. Ruled by Arpit on 2026-12-10, 2026-12-12 and 2026-12-16; built by W-307."
status: accepted
date: 2026-12-16
feature: "foxx across git worktrees — one index per checkout, own edits win, pending changes labelled — as a law"
owns: []
laws: [L0, L16]
timestamp: 2026-12-16T00:00:00Z
content_sha: 0213cb8649be068791b0717702d04f7c5c2482b77bf049eb39c9f45a809e7897
ratifies: "Arpit, 2026-12-10 (voice): I work on work trees … there will be two indexes … How do we make sure that the updated document is the only one that gets fetched? … I am in the main branch and I ask what is the latest node version … in the edited one it says node 20 … the answer should be that it is node 20 but the PR is yet to be merged. → 2026-12-12 (chat): the worktree could be symlinked so i want a place where i can mention the path of worktree dir … it should work with symlinked worktrees as well. → 2026-12-16 (voice), ruling each open question in turn, then: make sure laws are created. Everything that we discussed, we create laws for it."
---

# SR-LAW-16 — L16 — a checkout answers for itself; another checkout's work is shown only as pending

## §1 — For humans

**The law (L16).**

> **A checkout answers for itself.** A question reads only the index of the checkout it is asked from. foxx never indexes another checkout's files. A checkout's own latest edits are what answer. What another worktree has changed is shown only **beside** the answer, labelled **not merged** — never as the answer.

**Ruled by Arpit, 2026-12-10:** *"I am in the main branch and I ask what is the latest node version. Now in main it says 18 … in the edited one it says node 20 … the answer should be that it is node 20 but the PR is yet to be merged."* Re-ingesting before every question: *"I don't think that is possible … an AI agent is working on five, six work trees in parallel."* On 2026-12-16 he ruled the eight open questions one by one, and then asked for laws.

**Why it is a law.** Agents create worktrees by the dozen. Without a rule that outranks them, one document gets indexed twice, an agent answers from a copy it has already changed, and a change nobody has merged reads as the truth.

```mermaid
flowchart TD
    Q["a question, asked in one checkout"] --> I["read THIS checkout's index"]
    I --> E{"own files edited<br/>since they were indexed?"}
    E -->|yes| O["re-read them now — the edit answers"]
    E -->|no| A["answer from the index"]
    O --> A
    A --> P{"another worktree<br/>changed these documents?"}
    P -->|yes| L["shown beside the answer:<br/>pending, not merged"]
    P -->|no| D["done"]
```

<details>
<summary><b>ASCII twin</b></summary>

```text
   a question, asked in one checkout
        |
   read THIS checkout's index
        |
   own files edited since indexed?  -- yes --> re-read them now; the edit answers
        |
   answer
        |
   another worktree changed these documents?  -- yes --> shown beside: pending, not merged
```

</details>

⚠ **Built, with three named gaps.** The mechanism is [W-307](../archive/open/W-307-worktrees.md), in five phases. **Landed:** phase 1 (another checkout is never indexed; hooks install where git runs them), phase 2 (the worktree register, [SR-WORKTREES](0167_worktrees.md)), phase 3 (the freshness overlay — a checkout's own edits win in its own questions, with Node reading the overlay Python built), phase 4 (the pending lane — other worktrees' changes beside the answer, never in it, on `ask` and `foxx_search`, both readers) and phase 5 (the worktree story in the README and `docs/how-foxx-is-used.md`). **Not built:** the lane in `serve`, the stale-worktree doctor row and the 10 000-document latency measurement ([B-276](../work/BACKLOG.md)); `answer` shows no lane by decision.

---

## §2 — For agents

### Context

`.foxx/index/` is committed, so every checkout of a repository carries the index
of its own branch, and `.foxx/runtime/` is per checkout. Three things followed,
all found on 2026-12-10: a worktree in a non-dot folder inside the repository is
indexed twice by the checkout above it; a worktree answers from the index of its
branch point until something re-indexes it; and nothing tells a question in
`main` that a worktree has already changed the document it is citing.

<!-- LAW-TEXT:BEGIN L16 -->
- **L16** · **A checkout answers for itself.** A question reads only the index of the checkout it is asked from; foxx never indexes another checkout's files and never chooses between indexes. A file edited since it was indexed is re-read at question time, so a checkout's own latest bytes are what rank and what is cited — in every checkout, `main` included — and no committed index byte changes for it. What another worktree of the same repository has changed is shown only beside the checkout's own results, always labelled not merged, and never as the current answer. **The list of a machine's worktrees is local and is never committed.**
<!-- LAW-TEXT:END L16 -->

### Decision

1. **One committed index per checkout, and a question reads its own.** There is
   no step that compares indexes or picks one.
2. **Ingest never walks into another checkout** (Arpit, 2026-12-10). A directory
   holding its own `.git` entry is not entered, and a `sources.yaml` path that
   resolves into another checkout is skipped and reported. The skip is never
   written into a committed file.
3. **Re-ingesting before every question is refused** (Arpit, 2026-12-10). The
   cost of freshness grows with a checkout's own edits, never with the corpus or
   the number of worktrees.
4. **A checkout's own uncommitted edits win, in every checkout, `main`
   included** (Arpit, 2026-12-16). The file's hash against its index record
   decides what changed; a clock may only choose which files to re-hash
   ([L4](0006_LAW-4-deterministic.md)). The re-indexed copies live in
   `.foxx/runtime/` and are never committed.
5. **Another worktree's change is "pending" and is never the answer.** It is
   shown in a lane beside the asking checkout's results, labelled not merged.
   The asking checkout's own results are byte-identical with and without it.
6. **Pending changes come from three sources** (Arpit, 2026-12-16): git's own
   worktree list, the local worktree register, and lockmaster's change records
   when they exist. **Not** branches without a worktree, and **not** GitHub pull
   requests ([L5](0007_LAW-5-offline-by-default.md)).
7. **The pending lane is on by default** whenever something is pending (Arpit,
   2026-12-16); `--no-pending` turns it off for one question.
8. **Inside a worktree the lane points the other way** (Arpit, 2026-12-16): it
   says what `main` still says.
9. **Only a checkout of this same repository counts as a worktree.** A path is
   resolved to its real location and accepted only if its git directory leads
   to this repository's common git directory. foxx never reads another
   repository because its path was typed.
10. **Symlinked worktrees work** (Arpit, 2026-12-12). A worktree folder, an
    entry inside it and a single worktree path may each be a symlink; identity
    is the real path, so a worktree reachable two ways is one worktree.
11. **The worktree register is one file, local only, never committed** (Arpit,
    2026-12-16, against the recommendation of a committed file plus a local
    one): *"work trees are only for local setup. They don't need to be tracked
    in Git."* It names folders that hold worktrees, or worktrees one by one. It
    lives in the git common directory, the one place every worktree of a
    repository on a machine shares. **No folder name is hard-coded** — one
    person's convention is an entry that person writes.
12. **A missing register means git's own list only** (Arpit, 2026-12-16), and
    `foxx doctor --fix` writes the file. This is the exception
    [L12](0014_LAW-12-values-live-in-config.md) decision 3a states: the file
    never arrives with a clone. A register that exists with a key missing is
    still a hard error.
13. **lockmaster's records are read-only and optional** (Arpit, 2026-12-16).
    When present, a pending entry names its work item and status; without
    lockmaster everything works from decision 6's other two sources.
14. **The merge preview is parked** (Arpit, 2026-12-16) — answering as if a
    worktree had already landed is not part of this law.
15. **A document turned off stays off in the pending lane**
    ([L15](0017_LAW-15-off-means-off.md) decision 2).

### Consequences

- A question in `main` learns that a newer version exists without being told it
  is the truth.
- A fresh clone works with no worktree configuration at all (decision 12).
- Every question pays a small check of its own files, and of the files other
  worktrees claim. W-307 measures that before it builds the lane.
- **What it cannot do:** it stops another *repository*, not a far-diverged
  *branch*. The lane names the branch so a reader can judge.

### Alternatives considered

- **Re-ingest before every question** — refused by Arpit (decision 3).
- **Pick the newest copy across checkouts by timestamp** — refused: the answer
  would depend on the clock, and on a branch nobody has merged.
- **Merge pending changes into the results** — refused: an unmerged change
  would read as current.
- **A committed worktree list** — recommended as one of two files, and overruled
  by Arpit (decision 11).
- **A hard stop when the register is missing** — refused by Arpit (decision 12):
  it would break every fresh clone for a file that is never shared.

### Reference (required)

- [W-307](../archive/open/W-307-worktrees.md) — the build, in five phases, with
  the evidence and the measurements.
- [SR-LAW-12](0014_LAW-12-values-live-in-config.md) decision 3a — the exception
  decision 12 uses.
- [SR-WORK-CLEANUP](0070_WORK-cleanup.md) — what removes a finished worktree.

### Veto condition

**Reopen this decision if:** a checkout answers from another checkout's bytes without the "not merged" label, or one document is indexed twice because a worktree sat inside the repository.

**How to check it:** W-307's definition of done, items 1, 5, 6 and 7 — a nested or symlinked worktree is never indexed by another checkout; an uncommitted edit is what ranks in its own checkout; with no worktree and no edit every output is byte-identical; and from `main` a worktree's change appears only in the pending lane.

---

## References

**Records** — [SR-LAW-4](0006_LAW-4-deterministic.md) · [SR-LAW-5](0007_LAW-5-offline-by-default.md) · [SR-LAW-12](0014_LAW-12-values-live-in-config.md) · [SR-LAW-15](0017_LAW-15-off-means-off.md) · [SR-WORK-CLEANUP](0070_WORK-cleanup.md)

**Project docs** — [`archive/open/W-307-worktrees.md`](../archive/open/W-307-worktrees.md)
