---
type: Handoff
name: W-309
description: "Worktrees left by session a0fcc2d3-a588-4cd0-a00f-a03730c0d568 would lose data if removed"
item: W-309
filed: 2026-12-17
filed_by: "now-ledger.py (Claude Code)"
updated: 2026-12-19
updated_by: "Claude Code (Opus 5.5)"
ball: arpit
---

# W-309 — Worktrees left by session a0fcc2d3-a588-4cd0-a00f-a03730c0d568 would lose data if removed

## At a glance

| what | state |
|---|---|
| Worktrees left by session a0fcc2d3-a588-4cd0-a00f-a03730c0d568 would lose data if removed | ⏳ |

Filed at the end of session `a0fcc2d3-a588-4cd0-a00f-a03730c0d568`.

These worktrees were left untouched. Rule per worktree: **keep** (merge it or commit the files; the next cleanup removes it) or **drop** (only then may an agent force the removal and delete the unmerged branch).

- `/Users/arpitarya/my_programs/foxx/.claude/worktrees/W-307` — 61 modified, staged, deleted or untracked files

## Checked 2026-12-19 (Claude Code, read-only on the Mac checkout)

`git worktree list` now shows three worktrees, all marked *prunable*: their
`.git` files still point at the old `my_programs/fux` path from before the
rename to Foxx, so git can no longer open them. What each holds, compared
file by file against its own branch:

| worktree | branch | what differs | lost if dropped? |
|---|---|---|---|
| `W-307` | `lm/W-307` (landed) | 61 files, **all rebuilt index files** (`.fux/index/*`, `.fux/enrich/queue.tsv`) — derived output every landing rebuilds | nothing |
| `W-307-p5` | `lm/W-307-p5` — one commit, never landed (queued behind an edit in main, then the rename) | that commit plus two record edits | nothing: carried onto main on 2026-12-19 with fux → foxx applied |
| `strange-margulis-0481e9` | `claude/strange-margulis-0481e9` | its branch is on main | nothing |

**Recommendation: drop all three** (`git worktree prune` plus deleting the
folders, and the two `lm/W-307*` branches). It stays your call by SR-WORK-CLEANUP
decision 3.

**Model: NONE — Arpit's call.** Whether to keep or drop a worktree decides which unlanded work is lost, so no model makes it.

## Record affected

No SR affected — the rule is SR-WORK-CLEANUP.
