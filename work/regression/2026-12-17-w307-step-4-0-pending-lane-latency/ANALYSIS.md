---
type: Analysis
run: 2026-12-17-w307-step-4-0-pending-lane-latency
---

# Analysis — W-307 step 4.0

**Diagnosis:** the per-worktree stat manifest meets the bar with room; git does
not, in any form.

1. **Method A is the choice: 23.1 ms for six worktrees**, 46 % of the 50 ms bar.
   It is also the only method that finds *every* kind of difference the item
   defines (*"a file whose bytes differ from the asking checkout's indexed copy —
   committed on its branch or not"*) with one mechanism, and it is the machinery
   phase 3 already built: a worktree's manifest is the same file, written under the
   asking checkout's `.foxx/runtime/overlay/pending/`.
2. **git is out.** Even run six-wide in parallel, `git diff --name-only` costs
   100.7 ms — twice the bar — and sequentially 233.8 ms. Adding untracked files
   makes it worse (146.8 ms). The cost is process start-up, not work; it does not
   shrink with a smaller repository.
3. **lockmaster's claimed paths cost nothing (0.0 ms) but see only the worktrees
   lockmaster manages.** A plain `git worktree add` or `claude --worktree` session
   has no claim file. It is kept as an **optional enrichment** (item id and status
   on an entry, the item's decision 8), never as the detector.
4. **The directory walk must stay cached.** Without the cache (A2) the cost is
   59.3 ms — over the bar — which is why phase 3's walk cache (busted by a
   directory's mtime or a walk input moving) is what makes this method viable.
5. **Threads do not help** (B, 58.4 ms): the stat calls are cheap enough that
   thread start-up and the interpreter lock cost more than they save.

**Specific changes that follow** (each lands in this change):

- `src/foxx/pending.py` finds a worktree's changed files with the phase 3 manifest
  machinery, run over the OTHER worktree's files and compared against the ASKING
  checkout's index — one manifest and one cache per registered worktree.
- The pending lane is gated on **only worktrees whose changed documents carry a
  query term** being scored at all, so the cost of a question stays the detection
  (≈ 23 ms) plus scoring a few records, never six scans.
- **A 10 000-document corpus would put method A near 90 ms for six worktrees**
  (four times 23 ms, extrapolated, **not measured**). That is over the bar at the
  design point. It is stated in SR-WORKTREES as a known limit and filed as a
  backlog row, rather than claimed met: the bar was set for six worktrees of foxx's
  own size, and a corpus four times the size needs either a coarser fingerprint
  (a directory-level one, which misses same-directory edits) or Arpit's ruling on
  the bar.

**Unresolved, stated as unresolved:** whether a coarser fingerprint exists that
never misses an edit. None was found here; the manifest's exactness is what the
hash-decides rule needs.
