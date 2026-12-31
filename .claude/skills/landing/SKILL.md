---
name: landing
description: How a change reaches main in this repository — its own landing engine, `scripts/land`, from Claude Code or from Cowork. Use whenever you have edited files and they need to be committed, merged or landed on main; when a commit is refused or git says "Operation not permitted"; when work in a worktree is done; or before telling the decider anything about commits, worktrees, lock files or merging.
---

# Landing on main — `scripts/land`

`main` moves only through `scripts/land`, this repository's own landing engine
(`scripts/landing/`, standard-library Python, nothing to install). You never
need the decider for the mechanics of committing: it either lands your edits
or hands them to a session that can. **Do not ask the decider about commits,
lock files, worktrees, `index.lock` or "Operation not permitted". Do not try
another git command to get around a refusal.**

Run it from the repository's root: `scripts/land <command>` (or
`PYTHONPATH=scripts python3 -m landing <command>`).

## Cowork, or any session editing main's checkout directly

When your edits are done, name the files you changed and run:

```bash
scripts/land save -m "<item>: what changed and why" <path> <path> …
```

- **This surface can commit** → it lands now, like any change (checks run,
  one commit on `main`).
- **It cannot** (the Cowork bridge cannot remove files, or sees the Mac's
  repository from another path) → it prints `handed off …` and stops. That is
  success: the next Claude Code session in this repository lands it at its
  start or at the end of its next turn. Say one line — "handed to Claude Code
  to land" — and move on.

Name only the files *you* changed; another session's uncommitted edits may sit
in the same checkout. `scripts/land can-commit` says which case you are in.
Never run `git commit`, `git worktree`, `git worktree prune` or `rm` on git's
files from the Cowork bridge.

## Claude Code

- Start work as a change: `scripts/land start <item> --paths <path> …`, edit in
  its worktree. **At the end of every turn the `auto-land.py` hook lands what
  the change holds** — the change stays open, its worktree follows `main`, so
  conflicts stay small. `scripts/land submit -m "…"` when the item is finished
  lands it and removes the worktree.
- A `claude --worktree` session's worktree is adopted and landed the same way.
- If a landing is held (a check failed, a conflict), the hook tells you why:
  fix it in the worktree; it lands at the end of the next turn. It is not the
  decider's problem unless you cannot fix it.
- Edits made straight in main's checkout: the hook reminds you once —
  `scripts/land save -m "…" <paths>`.
- Handoffs from Cowork are landed by the hook (`scripts/land pickup`). If one
  goes red, the hook says why: fix the files where they are, in main's
  checkout — the end of the next turn retries the same change with them.
- A landing that says **waiting** is stopped only by uncommitted edits in
  main's checkout (another session's, often Cowork's). Do nothing: it lands
  by itself once they are committed, saved or undone. Never stash, revert or
  overwrite them to make it go.

## A cloud session, or a pull request

A session with no route to the Mac's checkout works on its own branch and opens
a pull request; merging it on GitHub is the landing. The same checks run there
because they are this repository's own (`landing.toml` `[checks]`).

Before editing a file in main's checkout by hand, run `scripts/land status`
(or `doctor`): it names any file there that an open change claims — edit that
one in the change's worktree instead, or your edit makes its landing wait.
Without hooks (Cowork), that is your only warning.

`scripts/land queue` shows what is waiting, held, handed off, landed or red.
`[land] auto = "off"` in `landing.toml` turns end-of-turn landing off.
