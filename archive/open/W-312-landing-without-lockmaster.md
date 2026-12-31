---
type: Handoff
name: W-312
description: "Arpit, 2026-12-31: everything lockmaster did is done without lockmaster — its engine is this repository's own scripts/land."
item: W-312
filed: 2026-12-31
filed_by: "Claude Code, cloud (Opus 5.5)"
updated: 2026-12-31
updated_by: "Claude Code, cloud (Opus 5.5)"
ball: done
---

# W-312 — land on main without lockmaster

**Arpit, 2026-12-20:** *"remove lockmaster from all 4 repos"*; then, 2026-12-31:
*"Everything the lock master did should be done without lockmaster."*

## At a glance

| step | what we do | state |
|---|---|---|
| 1 | Copy lockmaster's engine in as `scripts/landing/`, run by `scripts/land`, `install` dropped | ✅ |
| 2 | Point the hooks at it; `landing.toml` replaces `lockmaster.toml`; drop `.claude/lockmaster.lock` | ✅ |
| 3 | Port the engine's tests to `scripts/landing-tests/` and rework `tests/test_agent_hooks.py` | ✅ |
| 4 | SR-WORK-SESSION decision 15, the register, CLAUDE.md and the work files follow | ✅ |

## What was built

- `scripts/landing/` — lockmaster's (docketkit's) engine, standard-library
  Python, renamed `landing`: state in `<git common dir>/landing/` (an old
  `lockmaster/` is migrated), branches `land/`, the `Landing-Change` trailer.
- `scripts/land`; `landing.toml` (same checks, generated files and merge rules);
  `.gitattributes` from `scripts/land drivers`.
- The hooks `auto-land`, `block-main`, `claim-guard`, `now-ledger`, `work-files`
  and `worktree-cleanup` find the engine in `scripts/`; nothing pins them.
- `scripts/landing-tests/` (102 tests). `tests/test_agent_hooks.py` now checks
  the engine is here and every hook is registered once.

**Not changed:** the product's optional pending-lane reader
(`src/foxx/pending.py`, `node/src/pending.mjs`) still reads
`<common dir>/lockmaster/changes`, which is the product's behaviour for
consumers and Arpit's call (kept, 2026-12-31).

**On the Mac:** `scripts/land drivers` once, to register the merge drivers.

## Record affected

- [SR-WORK-SESSION](../../records/0060_WORK-session.md) decision 15
- [SR-WORK-CLEANUP](../../records/0070_WORK-cleanup.md) decision 14
