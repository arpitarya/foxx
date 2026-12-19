---
type: PreRegistration
description: "W-258 §1 (B-124 live): the as-ingested verdict on a real source that disappears. Bars frozen before any journalled answer was read."
item: W-258
date: 2026-12-19
---

# W-258 §1 — a source that disappears (pre-registration)

Written **before** any journalled answer of this run was read (SR-RS decision
10b). The bars are W-258 §1's, copied, not re-derived.

## Why this runs now, and where

- **Arpit, 2026-12-19 (project thread):** *"implement all build and testing work
  items resolve the blockers"*. That ends the hold he put on W-258 on 2026-10-25.
  The scope he ruled on 2026-10-25 still applies: §1 and §2, with §3 parked as B-274.
- **The surface is Claude's cloud container, not Arpit's Mac.** §1 needs real
  egress and no credentials. This container reaches `raw.githubusercontent.com`
  through an egress proxy, so the network path is real: TLS, a proxy and a CDN.
  The sample is that container, and every number is `informed`.
- **§2 (a real 429) is not run here.** The proxy authenticates GitHub API calls
  (`X-Ratelimit-Limit: 15000`, measured 2026-12-19), and no other rate-limiting
  public host is on the allowlist. §2 stays owed on a machine with plain egress.

## Corpus

A scratch repository, `/tmp/w258`, made with `foxx setup` and holding only URL
sources. Every source uses `fetch=http`, `decoder=prose`, `keep=true` and `ttl=0`,
so every answer re-checks its source:

- six real pages from `arpitarya/foxx@main`: `docs/why-foxx.md`,
  `docs/features.md`, `docs/how-foxx-is-used.md`, `docs/under-the-hood.md`,
  `CONTRIBUTING.md`, `SECURITY.md`
- one page created for this run, `w258-vanishing-source.md`, on branch
  `claude/project-thread-9p3mjk`. It is a page we control and then take down.

## Procedure

1. **Phase A, all sources reachable.** Run `foxx answer "<q>" --journal` once for
   each of the 24 questions in `evidence/questions.txt`. Capture
   `foxx doctor --json` → `evidence/doctor-A.json`.
2. **Take the page down.** Delete it with a commit on its branch. Wait until its
   raw URL returns 404, and record the time and status in `evidence/takedown.txt`.
3. **Phase B, one source gone.** Run the same 24 questions again with `--journal`.
   Capture `foxx doctor --json` → `evidence/doctor-B.json`.

## Bars (frozen)

| # | bar | from |
|---|---|---|
| A1 | after phase A, the journalled `as-ingested` share is **< `as_ingested_veto_share` (0.25)** | W-258 §1, SR-ACQUIRED veto |
| B1 | in phase B, every citation of the taken-down page reports **`as-ingested`**, verified with `match=True` against the acquired bytes | W-258 §1 |
| B2 | `foxx doctor --json`'s `freshness` block counts those verdicts, and the doctor row names the share | W-258 §1, SR-ACQUIRED Consequences |
| B3 | no citation of a reachable page is anything other than `current` in either phase | the veto's premise: *"a corpus whose sources are all reachable"* |

**Expected (stated, not a bar):** the phase B share sits well under 0.25, because
only a few of the 48 answers cite the vanished page.

The verdict is PASS only if all four bars pass. An ambiguous result goes to
Arpit. The report quotes shares and host names. It never quotes the journal, which
is gitignored (L9).
