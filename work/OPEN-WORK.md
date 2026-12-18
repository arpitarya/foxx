---
type: Queue
description: "The single live work queue, two lanes, plus the Blocked-on-Arpit inbox. The list only — its rules live in the record below."
governed_by: SR-WORK-OPEN-QUEUE
governed_by_path: records/0051_WORK-open-queue.md
---

# OPEN-WORK — what is still open

**This file is the LIST, plus the legend below** (Arpit, 2026-09-13).
Everything else — what the queue is, an item's lifecycle, the shape of a row,
ball precedence and the chain, ordering, how the inbox works, and what every
session owes — is stated once in
**[SR-WORK-OPEN-QUEUE](../records/0051_WORK-open-queue.md)** and is not repeated
here. Read that record before changing anything below it.

**A ball on every row, always one:** 🔴 blocked on Arpit, directly or through another item · 🟣 gated on a named date, directly or through another item · 🟡 waiting on another item, named right after the id — `waits on **W-mm**`, or `**<project> W-mm**` for another project's · 🟢 no blockers.
**Optional, after the ball:** 🧨 broken or getting worse · 🔺 do first (Arpit only). Full legend: [SR-WORK-OPEN-QUEUE](../records/0051_WORK-open-queue.md) rules 20–34.

---

## Blocked on Arpit

| what he decides | filed | age |
|---|---|---|
| 🔴 **W-307 landing** — phase 5 (docs, close) waits on main's uncommitted `work/OPEN-WORK.md`, `work/NOW.md`, `work/open/W-309-session-cleanup.md`: run `lockmaster save -m "W-309: file the cleanup item" work/OPEN-WORK.md work/NOW.md work/open/W-309-session-cleanup.md`, then it lands by itself | 2026-12-18 | 0 d |
| ↳ **blocks:** W-307 closing (code and records are on main; only the docs and the queue row wait) | | |
| 🔴 **W-309** — keep or drop each worktree in [the item](open/W-309-session-cleanup.md): removing it would lose data (SR-WORK-CLEANUP decision 3) | 2026-12-17 | 0 d |
| ↳ **blocks:** nothing else in the queue | | |
| 🔴 **W-258** — **on hold by his word** (2026-10-25, again): say when to run §1 (vanishing source, ~20 min) and §2 (a real 429). §3 parked as B-274. [the item](open/W-258-live-network-captures.md) | 2026-10-04 | 73d |
| ↳ **blocks:** nothing else in the queue | | |

---

## Open items (11)

### foxx build (2)

- 🔴 **W-309** · `arpit` — Worktrees left by session a0fcc2d3-a588-4cd0-a00f-a03730c0d568 would lose data if removed. Filed by now-ledger.py (Claude Code). [detail](open/W-309-session-cleanup.md)

- 🟢 **W-307** · `agent` — foxx across worktrees: never index another checkout, your own edits win, main shows unmerged changes as "pending", one local config names them. All ruled; ready to build. **Opus.** Filed by Arpit (Claude Code). [detail](open/W-307-worktrees.md)


### testing (2)

- 🟢 **W-281** · `agent` — capture driver built (DoD 1–4, never run); DoD 5 (≤ 30 min, timed) owed by the next capture. **Sonnet.** Filed by Arpit (Claude Code). [detail](open/W-281-capture-harness-speed.md)
- 🔴 **W-258** · `arpit` — on hold by Arpit's word (2026-10-25): §1 (a source vanishes, ~20 min) and §2 (a real 429) run when he says; §3 parked as B-274. Checklist and bars written. Filed by Arpit (Cowork). [detail](open/W-258-live-network-captures.md)

### adr update (0)



### research (7)

- 🟢 **W-303** · `cowork` — research: how to test the merged search properly — a big real package beside a real repo, checking it never pushes the repo's own answers down. No code. **Cowork.** Filed by Arpit (Cowork). [detail](open/W-303-merged-query-right-test.md)
- 🟢 **W-305** · `cowork` — the ingest engine in Rust, Python kept as fallback. R1–R8 ruled 2026-10-26; file the seven build steps, step 0 (measure on the Mac, **Sonnet**) first. **Cowork.** Filed by Arpit (Cowork). [detail](open/W-305-rust-ingest-core.md)
- 🟡 **W-268** waits on **W-305** · `cowork` — ingest of 10 000 docs in under a second; holds the goal and the clock, its build plan replaced by W-305's. **Cowork.** Filed by Arpit (Cowork). [detail](open/W-268-ingest-under-one-second.md)
- 🟢 **W-263** · `cowork` — research and propose the never-built `enriched` ingest mode: its overlap with `foxx enrich`, and whether it may write index records itself. No code. **Opus.** Filed by Arpit (Cowork). [detail](open/W-263-enriched-mode-proposal.md)
- 🟢 **W-265** · `cowork` — deep research: how foxx can better spot a question it cannot answer (the coverage floor tested no better than chance). No code. **Opus.** Filed by Arpit (Cowork). [detail](open/W-265-abstention-research.md)
- 🟢 **W-275** · `cowork` — is there a tool to tune `b`, `k1`, field weights, `section_weight` — or can one be built? Survey + proposal; train on retired sets, decide only via L13. No code. **Cowork.** Filed by Arpit (Cowork). [detail](open/W-275-ranking-tuner-research.md)
- 🟢 **W-280** · `cowork` — research: the intent cue lexicon tags 36 of 693 questions. Stronger cues, a yes/no doc type, or close until a consumer declares `[doctype]`; measurable under L13? **Cowork.** Filed by Arpit (Claude Code). [detail](open/W-280-intent-lexicon-research.md)

---
