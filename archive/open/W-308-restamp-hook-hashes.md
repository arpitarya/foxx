---
type: Handoff
name: W-308
description: "Arpit, 2026-12-16 (voice): one record test is red because three lockmaster hook files changed and the two records that own them were not re-stamped — file an item, Claude Code looks into it."
item: W-308
filed: 2026-12-16
filed_by: "Arpit (Claude Code, Fable 5.2)"
updated: 2026-12-16
updated_by: "Claude Code (Sonnet 5.5)"
ball: agent
---

# W-308 — re-stamp the three hook files two records own, so the ownership test is green

## At a glance

| step | what we do | what it gives us | state |
|---|---|---|---|
| 1 | Re-read the two records against the three hook files as they are now | we know whether the records are still true, or wrong | ✅ |
| 2 | Fix any sentence the new hooks made untrue | records that describe the hooks we run | ✅ |
| 3 | Re-stamp the two records' ownership hashes and content hashes | the ownership test is green | ✅ |
| 4 | Decide whether a lockmaster kit re-install should re-stamp by itself | this does not come back at the next kit update | ✅ answered below; the promotion is Arpit's call |

**Arpit, 2026-12-16 (voice):** *"Add a work item to fix it. I'll have Claude Code
take a look into it."*

**Model:** Claude Code, **Sonnet** — a read-and-re-stamp by the record. No
ruling owed unless step 1 finds a record that is now wrong.

## What is red

`tests/test_sr_owns_hash.py::test_every_claim_matches_what_it_owns`, and
`python scripts/sr-owns.py`, both name the same three:

| record | component it owns | last changed by |
|---|---|---|
| [SR-WORK-SESSION](../../records/0060_WORK-session.md) | `.claude/hooks/block-main.py` | `a160685a`, 2026-11-07 — lockmaster W-11, the kit re-installed |
| [SR-WORK-SESSION](../../records/0060_WORK-session.md) | `.claude/hooks/claim-guard.py` | `298c3261`, 2026-11-07 — lockmaster W-10 + W-15, the kit re-installed |
| [SR-WORK-NOW](../../records/0069_WORK-now.md) | `.claude/hooks/now-ledger.py` | `0f123b4c`, 2026-11-08 — lockmaster W-16, the kit from the published package |

**Cause:** the three files are lockmaster's kit, pinned in
`.claude/lockmaster.lock` and overwritten by `lockmaster install .`. Each
re-install changed the bytes; nothing re-stamped the `owns:` hash of the fux
record that claims the file.

**Seen 2026-12-16** while filing SR-LAW-15 and SR-LAW-16: it was the one failure
before that change and the one failure after it (1 650 passed). It was not
caused by it and was left alone.

## Does it block anything

- **Not a landing.** `lockmaster.toml` runs `sr-hash.py` as its `records` check,
  and that is green. Its own header says `scripts/sr-owns.py` *"belongs in
  [checks] once main is green on it"* — it is not in `[checks]` today.
- **It does block that promotion.**
- 🧨 **CI runs the whole unit suite** (`.github/workflows/ci.yml`: `pytest … tests`),
  so this test is red there too — on `main` and on every change, whatever the
  change is. Not checked from this session: the state of the last CI run.

## Definition of done

1. SR-WORK-SESSION and SR-WORK-NOW re-read against the three files; any decision
   the kit's changes made untrue is amended (law zero, third obligation).
2. `python scripts/sr-owns.py --write 0060 0069`, then
   `python scripts/sr-hash.py --write 0060 0069`; `sr-owns.py` and
   `test_sr_owns_hash.py` green.
3. A written answer to step 4 — one of: `lockmaster install` gains a re-stamp
   step for the repository it installs into (a lockmaster item, cross-project);
   the kit's files stop being claimed by fux records by content hash; or the
   re-stamp stays a manual step named in SR-WORK-SESSION. Arpit decides if the
   answer changes a record's rule.
4. `sr-owns.py` proposed for `lockmaster.toml` `[checks]` once green — its own
   header asks for it. Arpit's call.

## Records

SR-WORK-SESSION (0060) and SR-WORK-NOW (0069) — re-read, amended only if
untrue, re-stamped. SR-WORK-OWNERSHIP (0054) names the gate; not amended.

## Hazards

- **Re-stamping without re-reading is the failure this gate exists to catch.**
  A hash moves on a typo and on a redesign alike.
- ⚠ `records/0069_WORK-now.md` already carries another session's edit in the
  working tree. Re-derive the tree's state before stamping, and stamp what is
  actually there.
- These three files are the kit's: do not edit them here to make a hash match —
  `lockmaster doctor` reports it and the next install overwrites it.

## Outcome (2026-12-16, Claude Code, Sonnet 5.5)

1. **Re-read.** Both records still describe the three hooks; two facts were
   missing from SR-WORK-SESSION decision 15 and were added: `block-main.py` lets
   a plain `git push` of `main` pass (the decider, 2026-10-26), and
   `claim-guard.py` also warns on a primary-checkout edit to a path a live change
   claims (lockmaster W-10). SR-WORK-NOW was untrue in nothing.
2. **Re-stamped** 0060 and 0069 (`sr-owns.py --write`, then `sr-hash.py --write`);
   `sr-owns.py`, `sr-hash.py` and `tests/test_sr_owns_hash.py` are green.
3. **Step 4, the answer:** the third option, as the cheapest honest one — the
   re-stamp stays a manual step after `lockmaster install .`. It is not yet
   *named* in SR-WORK-SESSION: naming it changes a rule, so it waits for Arpit.
   The mechanical fix is the same as DoD 4: with `sr-owns.py` in
   `lockmaster.toml` `[checks]`, a kit re-install that moves a claimed hook is
   refused until the records are re-stamped, which is how this went unseen from
   2026-11-07 to 2026-12-16.
4. **DoD 4 — Arpit's call, not made:** add
   `owns = '… scripts/sr-owns.py'` to `[checks]`. It is green on this tree.
   `lockmaster.toml` is owned by SR-WORK-SESSION, so the same change re-stamps
   that record.
