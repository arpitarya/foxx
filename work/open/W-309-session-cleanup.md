---
type: Handoff
name: W-309
description: "Worktrees left by session a0fcc2d3-a588-4cd0-a00f-a03730c0d568 would lose data if removed"
item: W-309
filed: 2026-12-17
filed_by: "now-ledger.py (Claude Code)"
updated: 2026-12-17
updated_by: "now-ledger.py (Claude Code)"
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

**Model: NONE — Arpit's call.** Whether to keep or drop a worktree decides which unlanded work is lost, so no model makes it.

## Record affected

No SR affected — the rule is SR-WORK-CLEANUP.
