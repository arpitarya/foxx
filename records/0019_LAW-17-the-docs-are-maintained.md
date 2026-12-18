---
type: Standing Record
kind: law
name: SR-LAW-17
title: "SR-LAW-17 (0019) — L17 — every foxx command is documented, and the documentation is maintained in the same change"
description: "Every command foxx has — what it does, its arguments, every flag and how it is used — is documented, and the documentation changes in the same change as the command. docs/commands.md is generated from the CLI itself, held equal by a test and rebuilt at every landing; every command carries usage examples the real CLI parses; the handbook's command tables name every command. Ruled by Arpit on 2026-12-16."
status: accepted
date: 2026-12-16
feature: "the command documentation is always maintained — as a law"
owns: [scripts/gen-commands.py@bf676abf4b7f, tests/test_commands_doc.py@a0510e2b9c06]
laws: [L0, L17]
timestamp: 2026-12-16T00:00:00Z
content_sha: 6f1fb2cca8a83398923ca9f9c9e23126aad2128849ea30a45407943d593ff1ab
ratifies: "Arpit, 2026-12-16 (voice): Here is what I want. I want a doc detailed documentation on how Fox works and what all commands are there. and how they can be used. And it should always be maintained. → Create a law that the document should be maintained."
---

<!-- COMPONENTS-START — GENERATED from records/README.md's OWNERSHIP and DESCRIBES tables by scripts/gen-components.py. Do not edit by hand: change the table, then run `python scripts/gen-components.py --write`. -->

**Owns** — the components this record decides:

- [`scripts/gen-commands.py`](../scripts/gen-commands.py) · file
- [`tests/test_commands_doc.py`](../tests/test_commands_doc.py) · file

<!-- COMPONENTS-END -->

# SR-LAW-17 — L17 — every foxx command is documented, and the documentation is maintained in the same change

## §1 — For humans

**The law (L17).**

> **Every foxx command is documented, and the documentation is maintained in the same change as the command.** What each command does, its arguments, every flag and how it is used — kept true by generating it from the CLI itself, and by tests that fail when it falls behind.

**Ruled by Arpit, 2026-12-16 (voice):** *"I want a doc detailed documentation on how Fox works and what all commands are there. and how they can be used. And it should always be maintained."* — then: *"Create a law that the document should be maintained."*

**Why it is a law.** Documentation goes stale one forgotten change at a time. On the day this law was written, the handbook's command tables were missing eight of the twenty-nine commands — `correct`, `inspect`, `lexical`, `observers`, `output`, `pack`, `serve` and `verify` — and listed fewer than half of the flags. Nobody had decided to leave them out; nothing stopped it.

```mermaid
flowchart LR
    C["a change to a command<br/>(new verb, new flag, renamed, removed)"] --> G["regenerate docs/commands.md<br/>from the CLI"]
    C --> H["update the handbook row<br/>and the usage examples"]
    G --> T{"tests/test_commands_doc.py"}
    H --> T
    T -->|green| L["lands"]
    T -->|red| X["does not land"]
```

<details>
<summary><b>ASCII twin</b></summary>

```text
   a change to a command --+--> regenerate docs/commands.md from the CLI --+
                           +--> update handbook row + usage examples ------+--> test: green -> lands
                                                                                     red   -> does not land
```

</details>

---

## §2 — For agents

### Context

foxx had a long-form handbook (`docs/handbook.html`) and five usage stories
(`docs/how-foxx-is-used.md`), both hand-written, and no reference that listed
every command and flag. The handbook's registry trigger said *"a verb … changes"*
— a rule with no check behind it, and it had drifted.

<!-- LAW-TEXT:BEGIN L17 -->
- **L17** · **Every foxx command is documented, and the documentation is maintained in the same change as the command.** [`docs/commands.md`](../docs/commands.md) lists every command, its arguments, every flag and usage examples; it is generated from the CLI by `scripts/gen-commands.py`, held equal by a test and rebuilt at every landing, so it cannot fall behind the code. Every command has usage examples that the real CLI parses, and [the handbook](../docs/handbook.html)'s command tables name every command. A change that adds, removes, renames or changes a command or a flag updates all of them in that same change.
<!-- LAW-TEXT:END L17 -->

### Decision

1. **`docs/commands.md` is the complete command reference, and it is generated.**
   `scripts/gen-commands.py` reads `foxx.cli.build_parser()` — the parser the CLI
   actually runs — and writes every command, its arguments, every flag and its
   help text. Flags most commands share are documented once, at the top.
2. **How each command is used is hand-written, and required.** The generator's
   `EXAMPLES` table holds usage lines for every command. A command without
   examples, or an example the real CLI rejects, fails the test.
3. **Every command is placed in a reader's group** (set up, index, ask, explore,
   improve, serve, share). A new command is never filed in a catch-all.
4. **The handbook's command tables name every command.** The handbook stays the
   long-form guide — *why* each command exists and how the pieces fit — and it
   links to `docs/commands.md` for the full flag list.
5. **Same change, always.** A change that adds, removes, renames or changes a
   command or a flag regenerates `docs/commands.md` and updates the examples and
   the handbook row in that change. A help string that is wrong is fixed in the
   CLI, never in the generated page.
6. **Three gates, each mechanical.**
   [`tests/test_commands_doc.py`](../tests/test_commands_doc.py) checks decisions
   1–4 on every run of the unit suite (CI runs it on every change);
   `lockmaster.toml [generated]` rebuilds `docs/commands.md` at every landing, so
   `main`'s page matches `main`'s CLI; and the doc registry names the three
   documents with this law as their trigger.
7. **What the tests cannot check stays a duty.** Whether the handbook's prose
   still describes what a command does, and whether `docs/how-foxx-is-used.md`'s
   stories still hold, is judgement. The session that changes a command re-reads
   both (law zero's third obligation).

### Consequences

- The command reference can no longer drift from the code: the drift is a red
  test.
- Adding a command now costs three small edits — the verb, its examples, its
  handbook row — and the test names whichever is missing.
- The generator imports the CLI, so it runs on the engine's Python (L7), not on
  a bare `python3` older than 3.12.
- **2026-12-18, recorded late:** W-307 phase 2 (`063d4e27a`, 2026-12-16) added
  `worktrees` to `scripts/gen-commands.py`'s GROUPS and EXAMPLES — the edit this
  law requires of a new command — without touching this record in that commit.
  The change stands; `records/RULE-SINCE`'s eighth entry moves the freshness
  baseline past it.

### Alternatives considered

- **A hand-written reference with a reviewer's promise** — refused: that is what
  drifted.
- **`foxx --help` output pasted into a doc** — refused: argparse's help layout is
  not a document, and it carries no examples.
- **Generating the whole handbook** — refused: its value is the *why*, which no
  parser holds. The generated page carries the facts; the handbook carries the
  reasons.

### Reference (required)

- [`scripts/gen-commands.py`](../scripts/gen-commands.py) — decisions 1–3.
- [`tests/test_commands_doc.py`](../tests/test_commands_doc.py) — decision 6.
- [`docs/commands.md`](../docs/commands.md) · [`docs/handbook.html`](../docs/handbook.html) · [`docs/how-foxx-is-used.md`](../docs/how-foxx-is-used.md).
- [SR-CLI](0101_cli-surface.md) — the command surface this law documents.
- [SR-WORK-DOCS](0059_WORK-docs.md) and [SR-WORK-REGISTRY](0067_WORK-registry.md) — the documentation rules and the registry rows.

### Veto condition

**Reopen this decision if:** a foxx command, or a flag, exists that `docs/commands.md` does not show, or a command has no usage example.

**How to check it:** `python scripts/gen-commands.py --check` exits 0, and `pytest tests/test_commands_doc.py` passes.

---

## References

**Code** — [`scripts/gen-commands.py`](../scripts/gen-commands.py) · [`tests/test_commands_doc.py`](../tests/test_commands_doc.py)

**Records** — [SR-CLI](0101_cli-surface.md) · [SR-WORK-DOCS](0059_WORK-docs.md) · [SR-WORK-REGISTRY](0067_WORK-registry.md)

**Project docs** — [`docs/commands.md`](../docs/commands.md) · [`docs/handbook.html`](../docs/handbook.html) · [`docs/how-foxx-is-used.md`](../docs/how-foxx-is-used.md)
