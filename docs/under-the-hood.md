---
type: Guide
description: "Under the hood — the architecture diagrams, the laws foxx is built under, security and sensitive text, the roadmap, the release status, and the reading order for contributors. Moved out of the README on 2026-12-16 (Arpit's ruling, SR-WORK-DOCS decision 15)."
---

# Under the hood

> **foxx** is pronounced **"fox"**. It is the index for the playbook of how an AI agent should work.

For contributors and anyone who wants to know how foxx is built and governed. Start at the [README](../README.md) if you only want to use it.

## Architecture diagrams

| | |
|---|---|
| **The whole idea** | ![foxx in three boxes](architecture-high-level.png) |
| **How `ask` ranks** | ![the ask pipeline](architecture-ask.png) |
| **How `answer` quotes and checks** | ![the answer pipeline](architecture-answer.png) |
| **Decoders** | ![how other formats are read](architecture-decoders.png) |
| **Python and Node** | ![the two readers, component for component](architecture-two-readers.png) |
| **Every plane** | ![what is committed and what is not](architecture-detailed.png) |

The SVG sources:

- [The whole idea in one picture](../work/architecture-high-level.svg)
- [How `ask` works](../work/architecture-ask.svg) · [how `answer` works](../work/architecture-answer.svg) · [decoders](../work/architecture-decoders.svg)
- [Python and Node, component for component](../work/architecture-two-readers.svg)
- [Every plane, what is committed and what isn't](../work/architecture-detailed.svg)
- [The paper](paper/the-foxx-index-paper.md), the architecture of record, with twenty diagrams

## The laws foxx is built under

Every decision of record lives in the [SR register](../records/README.md) ([SR-LAWS](../records/0001_LAWS.md)):
[L0 SRs are the source of truth](../records/0002_LAW-0-authority.md) ·
[L1 a retired SR is archived](../records/0003_LAW-1-retired-records-archived.md) ·
[L2 `$0`, FOSS-only](../records/0004_LAW-2-zero-cost.md) ·
[L3 content never durable](../records/0005_LAW-3-content-never-durable.md) ·
[L4 deterministic](../records/0006_LAW-4-deterministic.md) ·
[L5 offline by default](../records/0007_LAW-5-offline-by-default.md) ·
[L6 say "index"](../records/0008_LAW-6-say-index.md) ·
[L7 Python ≥ 3.12](../records/0009_LAW-7-python-312.md) ·
[L8 Node ≥ 22](../records/0010_LAW-8-node-22.md) ·
[L9 use record never committed](../records/0011_LAW-9-use-record.md) ·
[L10 build output, never source](../records/0012_LAW-10-bundled-output.md) ·
[L11 the sealed answer key is closed to Claude](../records/0013_LAW-11-sealed-answer-key.md) ·
[L12 every value lives in a config file](../records/0014_LAW-12-values-live-in-config.md) ·
[L13 a ranking change ships only through the standing bar](../records/0015_LAW-13-the-standing-bar.md) ·
[L14 the machine budget is always followed](../records/0016_LAW-14-machine-budget.md) ·
[L15 a document turned off is never shown, anywhere](../records/0017_LAW-15-off-means-off.md) ·
[L16 a checkout answers for itself](../records/0018_LAW-16-a-checkout-answers-for-itself.md) ·
[L17 every command is documented, and the docs are maintained](../records/0019_LAW-17-the-docs-are-maintained.md).
The laws were renumbered on 2026-09-28; an older document is read through [SR-LAWS](../records/0001_LAWS.md) decision 2a.

## Security and sensitive text

- `.foxx/config/pii.toml` redacts matches before anything reaches the committed index; foxx will not run without it ([SR-PII](../records/0148_pii.md)).
- `.foxx/config/refusals.toml` stops a sign-in wall being indexed as the page behind it ([SR-REFUSAL](../records/0146_refusals.md)).
- Only explicit, opt-in commands touch the network, and they say so on stderr ([L5](../records/0007_LAW-5-offline-by-default.md)).
- To report a vulnerability, see [SECURITY.md](../SECURITY.md).

## Reading order for contributors

1. [`CONTRIBUTING.md`](../CONTRIBUTING.md): build, test and what a pull request owes
2. [`docs/index.md`](index.md): the map of every doc in the repo
3. [The SR register](../records/README.md): every decision of record
4. [The paper](paper/the-foxx-index-paper.md): what ships, what was measured, what was designed and not built
5. [Sibling environments](../work/setup/README.md): the sandbox, measurement lab and benchmark harness
6. [`CLAUDE.md`](../CLAUDE.md): how work is done here, for people and agents

## Roadmap

From the live queue, [`work/OPEN-WORK.md`](../work/OPEN-WORK.md):

| | what | state |
|---|---|---|
| ✅ | Index-and-refer engine, Python and Node readers, MCP, LSP, VS Code extension | released |
| ✅ | Decoders and fetchers as `foxx-decoder-*` / `foxx-fetcher-*` packages, declared in `.foxx/config/plugins.toml` | released, 5.0.0 |
| ✅ | Packages ship their own index; one query over repo + pinned packages; `foxx pack` | released, 5.1.0 |
| 🔜 | Live URL-source checks: a vanished source, a real rate limit, parallel signed-in fetches | checklist written; waiting on a hands-on session |
| 🧭 | Ingest of 10,000 documents in under a second | proposal filed; order to be decided |
| 🧭 | Better abstention, ranking-parameter tuning, a stronger intent lexicon | research |

## Status

**`7.1.0` is the latest release** on PyPI (`pip install foxx-engine`) and npm (`npm install foxx-engine`). The index format is versioned, and foxx tells you when to run `foxx ingest --full`. Every change is in [`CHANGELOG.md`](../CHANGELOG.md).

⭐ **Star the repo** if foxx saved you, or your agent, from one confident wrong answer. It's how other people find it. 👀 **Watch → Custom → Releases** to hear about new versions.
