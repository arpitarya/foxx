---
type: Standing Record
kind: law
name: SR-LAW-15
title: "SR-LAW-15 (0017) — L15 — a document turned off is never shown, anywhere"
description: "A repository may turn a document off: it stays in the index and is never shown, cited, pinned or linked from, on any surface, for every asker its rule matches. Off may depend on the asker's git email. It hides and never locks, it moves no other document's score, and every answer records who asked and which rules applied. Ruled by Arpit on 2026-12-10 and 2026-12-16; built by W-306."
status: accepted
date: 2026-12-16
feature: "documents turned off — indexed, never shown — as a law"
owns: []
laws: [L0, L15]
timestamp: 2026-12-16T00:00:00Z
content_sha: ca6dcef7fb44de95543fede6ba32c1eb08f1c3f27ca6a308566967b232e2f5de
ratifies: "Arpit, 2026-12-10 (voice, then chat): let's say I want certain documents to be turned off, and even though they are indexed, but never reply from those … I was thinking maybe based on get user email … It should go off everywhere. → 2026-12-16 (voice), ruling each open question in turn, then: Yes, write that exception. And make sure laws are created. Everything that we discussed, we create laws for it. And write it down. It could be one or multiple laws."
---

# SR-LAW-15 — L15 — a document turned off is never shown, anywhere

## §1 — For humans

**The law (L15).**

> **A document turned off is never shown — anywhere.** It stays in the index. It is never shown, cited, pinned or linked from, on any surface foxx has, for every asker its rule matches. Off may depend on who is asking, by git email. **It hides; it never locks.**

**Ruled by Arpit, 2026-12-10:** *"I want certain documents to be turned off, and even though they are indexed, but never reply from those."* — *"It should go off everywhere."* On 2026-12-16 he ruled the five open questions one by one, and then: *"make sure laws are created. Everything that we discussed, we create laws for it."*

**Why it is a law and not a feature note.** "Off" is a promise about every surface foxx has now and every one it gains later. A surface built next year by a session that never read the work item would leak a turned-off document — unless the rule outranks that session.

```mermaid
flowchart LR
    Q["a question, from one asker"] --> R["rank every document<br/>(off ones still count in the statistics)"]
    R --> F{"off for this asker?"}
    F -->|no| S["shown"]
    F -->|yes| H["never shown — the next result moves up"]
    H --> W["the answer records who asked<br/>and which rules applied"]
```

<details>
<summary><b>ASCII twin</b></summary>

```text
   a question, one asker --> rank every document --> off for this asker?
                                                       no:  shown
                                                       yes: never shown; the next result moves up
                                                            the answer records who asked and which rules applied
```

</details>

**Built (W-306, 2026-12-16)** on every surface except the pending lane, which is [W-307](../archive/open/W-307-worktrees.md)'s ([L16](0018_LAW-16-a-checkout-answers-for-itself.md)). Its tests are `tests/query/test_off.py`, `tests/query/test_off_node_twin.py`, `tests/serve/test_off_routes.py` and `tests_e2e/test_off_verb.py`.

---

## §2 — For agents

### Context

Until this law, foxx had one way to keep a document out of an answer: keep it out
of the index (`.foxx/.foxxignore`). That removes its terms, its statistics and its
edges for everybody. Arpit asked for something else — a document that is **in**
the index and is **never shown** — and for it to depend on who asks.

<!-- LAW-TEXT:BEGIN L15 -->
- **L15** · **A document turned off is never shown — anywhere.** A document a repository turns off stays in the index and is never shown, cited, pinned or linked from, on any surface, for every asker its rule matches. Off is declared in `.foxx/sources.yaml` and read at question time, and it may depend on the asker's git email. **It hides and never locks** — it is not access control and is never presented as one. Turning a document off moves no other document's score, and every answer records who asked and which rules applied.
<!-- LAW-TEXT:END L15 -->

### Decision

1. **Off is not exclude.** `.foxx/.foxxignore` keeps a file out of the index. An
   off document is in the index — terms, statistics, edges — and is never
   shown. Switching it on or off needs no re-ingest.
2. **Off means off everywhere** (Arpit, 2026-12-10). Every surface that shows,
   cites, pins or links a document honours it: `ask`, `find`, `answer` and the
   refer plane, pins, graph neighbours, the explorer, the MCP tools, the
   language server, and the pending lane of
   [L16](0018_LAW-16-a-checkout-answers-for-itself.md). **A surface added later
   honours it in the change that adds it.**
3. **An off document's links go silent** (Arpit, 2026-12-10). Its out-edges and
   anchor text stop helping the documents they point to. Accepted cost: a
   target whose main linker is off may rank lower.
4. **Off beats a pin** (Arpit, 2026-12-16). A document that is pinned and off is
   not shown, and `foxx doctor` warns about the conflict.
5. **Off may depend on the asker's git email** (Arpit, 2026-12-10) — a plain
   entry is off for everyone; `for` turns it off when the email matches;
   `unless` turns it off when it does not.
6. **No git email fails closed** (Arpit, 2026-12-16). `for` rules do not match,
   `unless` rules do, and a plain off is unaffected.
7. **It hides; it never locks** (Arpit, 2026-12-10). The file is still in the
   repository and anyone can change their git email. Every document that
   describes this feature says so in those words.
8. **Turning a document off moves no other document's score.** Corpus
   statistics keep counting it; only membership of the results changes, and the
   next result moves up.
9. **Every answer records who asked and which rules applied** (Arpit,
   2026-12-16, against the recommendation to record the rules alone): the
   provenance receipt carries the asker's email and every matched rule, so a
   difference between two people's answers can be traced. The receipt holds a
   personal email and is never committed
   ([L9](0011_LAW-9-use-record.md)).
10. **The email is read with one git command and held in memory only** (Arpit,
    2026-12-16). Nothing about it is written to disk. A long-running server
    re-reads it when the git configuration it came from changes.
11. **The same inputs give the same answer** ([L4](0006_LAW-4-deterministic.md)):
    the index, `.foxx/sources.yaml` and the asker's email. The email is the third
    input, and decision 9 is what makes it visible.

### Consequences

- Two people can get different answers to one question from one committed
  index. That is the feature; decision 9 is its audit trail.
- A team cannot use this to keep a secret. Decision 7 says so wherever the
  feature is described.
- Every new surface owes one check. Decision 2 puts that in the change that
  adds the surface.

### Alternatives considered

- **A zero weight in `tune.toml`** — refused: that table reweights, and zero
  there was already refused as "exclude". Off is a third thing.
- **A flag written into the committed index record** — refused: a config line
  would rewrite committed bytes, and the email condition cannot be committed at
  all.
- **Hidden from answers only, still listed in search** — refused by Arpit:
  *"It should go off everywhere."*
- **The receipt records the rules and not the email** — recommended, and
  overruled by Arpit (decision 9).
- **A disk cache for the email** — refused by Arpit for memory only: a stale
  disk cache shows one person another person's view.

### Reference (required)

- [W-306](../archive/open/W-306-documents-turned-off.md) — the build, its
  definition of done and its tests (closed 2026-12-16; archived).
- [SR-SOURCES](0116_url-list.md) — where the off list is declared.
- [SR-RANKING](0111_ranking.md) — the one scorer an off document leaves by.
- [SR-PROVENANCE](0142_provenance.md) — the receipt of decision 9.

### Veto condition

**Reopen this decision if:** a document that is off for an asker reaches that asker on any surface.

**How to check it:** run the four test files named in §1 — a turned-off document appears on no surface for a matched asker, and every other document's score is byte-identical with and without the off list.

---

## References

**Records** — [SR-LAW-4](0006_LAW-4-deterministic.md) · [SR-LAW-9](0011_LAW-9-use-record.md) · [SR-LAW-16](0018_LAW-16-a-checkout-answers-for-itself.md) · [SR-SOURCES](0116_url-list.md) · [SR-RANKING](0111_ranking.md) · [SR-PROVENANCE](0142_provenance.md)

**Project docs** — [`work/open/W-306-documents-turned-off.md`](../archive/open/W-306-documents-turned-off.md)
