---
type: Guide
description: "Why foxx, in detail — foxx in plain words, how it differs from grep, how it pairs with Graphify, what has been measured (failures included), who it is for and who it is not, and the FAQ. Moved out of the README on 2026-12-16 (Arpit's ruling, SR-WORK-DOCS decision 15) so the README sells the playbook and shows how to use it."
---

# Why foxx

> **foxx** is pronounced **"fox"**. It is the index for the playbook of how an AI agent should work.

The [README](../README.md) makes the case in one page: the playbook, a week with it, and how to use it. This page is the long form — the comparisons, the measurements and the questions people ask.

## In plain words

- **foxx is a card catalogue for your team's documents.** It doesn't copy the books; it notes which words are on which pages.
- **The catalogue lives in your git repo**, so everyone who clones it, and every tool they use, searches the same thing.
- **Ask a question and foxx points to the page**, quotes the lines, and tells you whether the page has changed since it was catalogued.
- **If nothing in your documents answers it, foxx says so** instead of guessing.
- **Your coding agent is the first customer.** foxx hands it ranked evidence with line numbers, and a refusal when there is none, so it stops inventing.
- **No AI runs inside foxx.** It is arithmetic over words, so the same question gets the same answer on every machine. That is also why it works with no AI at all: the same index is a search engine for people and scripts.

## Why not just grep?

`grep` and `rg` are the right tool when you know the string. foxx is for when you know the *question*.

| | `grep` / `rg` | **foxx** |
|---|---|---|
| Finds a string you already know | ✅ | ✅ `foxx find` |
| Ranks documents for a question | ❌ every line, in file order | ✅ BM25F, field-weighted, best page first |
| Says "I don't know" | — | ✅ a confidence band, and a refusal below it |
| Cites what it found | lines, unranked | ✅ exact line ranges, plus a **current / stale** verdict against the source |
| Same result on every machine | ✅ | ✅ byte-identical |
| Index reviewable in a pull request | — | ✅ plain JSONL, diffs like code |
| Reads PDF, Word, Excel, slides, wiki pages | ❌ | ✅ through declared decoder packages |
| Needs anything hosted | no | no |

- 🗂 **Clone and ask.** The index lives in `.foxx/index/`. Every clone searches the same thing: yours, a teammate's, CI's and your agent's. Nothing to deploy.
- 🔍 **Answers you can audit.** `answer` re-reads the cited lines from the source and says whether they still match. `--receipt` records the index, settings and source shas an answer came from, and `foxx verify` checks a receipt against the tree.
- 🔒 **Offline unless you ask.** No telemetry and no network on any default path. PII is redacted before anything is committed.
- 🧾 **Your docs never move.** foxx stores statistics, not content. Sources stay in the repo or in the system that owns them.
- 🤖 **Agents first, everyone else free.** `foxx setup` writes ready-made skills for Claude Code, Codex, GitHub Copilot and Kiro; that is the primary path. Turn them off with `--no-agents` and the same index is still a search engine for people and scripts.

## Measured, not assumed

Every claim ships with a pre-registered bar and a published run, **including the ones that failed.**

- ⚡ **27.2 ms** worst-case p95 for warm `ask --fast` over **8,870 RFCs**, against a 150 ms bar ([run](../work/regression/2026-08-12-m2-accelerator/report.md)). The fast path must return byte-identical results to the full scan.
- 🕸 **24/24** on a graded 66-document graph corpus, with the derived graph hashing identically on x86-64 Linux and arm64 macOS ([run](../work/regression/2026-08-22-graph-acceptance/report.md)).
- 📦 **19/20** plain-words questions found the right rule in the top five of a published rule pack, the spike that gated package indexes ([run](../work/regression/2026-10-25-w298-step1-codelaw-rules/report.md)).
- 🪦 **Failures kept on file.** Index pruning failed its gate ([verdict](../work/regression/2026-08-09-pruning-rerun/VERDICT.md)). A dense embedding lane fixed 0 queries and broke 2, so it was deleted ([verdict](../work/regression/2026-08-24-dense-lane-gate/VERDICT.md)).

## foxx and Graphify

**foxx indexes your playbook. [Graphify](https://github.com/safishamsi/graphify) maps your code.** They are two halves of what a coding agent needs to know, and they are built to sit side by side.

| | **foxx** | **Graphify** |
|---|---|---|
| Answers | *how the team works* — decisions, rules, runbooks, lessons | *how the code is built* — what calls what, where a thing lives |
| Reads | what your team wrote down: Markdown, PDF, Office, wiki pages, through declared decoders | source code (tree-sitter, about 40 languages), plus docs and media through a model-assisted pass |
| Hands the agent | the ranked page, its exact lines, and a *current / stale* verdict | a graph of nodes and edges to walk |
| When nothing matches | a refusal: *the playbook is silent* | the nearest part of the graph |
| Model inside | none, ever — the same answer on every machine | none for code; the doc pass uses your assistant's model |
| Lives | committed to git, so a clone searches the same thing | built locally from the repo |

**Which one does the agent ask?**

- *"How do we deploy payments?"*, *"Why did we choose Postgres?"*, *"What must never happen in a migration?"* → **foxx**.
- *"What calls `charge()`?"*, *"Where is retry handled?"*, *"What depends on this module?"* → **Graphify**.
- *"Change the retry logic the way we agreed after the outage"* → **both**: foxx finds the decision and the lesson that bind the change, Graphify finds the code.

**Why not let one tool do both?** Code changes every commit and is best read as structure. A rule is read as words, and the agent has to quote it exactly and know it is still true. foxx does only that second job, so its answer can be cited, checked and refused.

**Running both:**

```bash
pip install foxx-engine && foxx setup && foxx ingest   # the playbook
uv tool install graphifyy && graphify install           # the code (see Graphify's README)
```

`foxx setup` writes the skills and `AGENTS.md` lines that send playbook questions to foxx; Graphify installs its own `/graphify` skill. Both also serve MCP (`foxx mcp`).

## Is foxx for you?

**Choose foxx when:**

- your coding agents keep answering from **stale or invented** context, and you want every answer tied to lines you can check (the primary case);
- you want **search over what your team wrote down**, from a fresh clone and in CI, with **nothing to host and no key to manage**;
- your knowledge is **spread across formats**: Markdown, PDFs, Office files, wiki pages;
- you need answers that are **reproducible and auditable**, such as for regulated or review-heavy work;
- you maintain a library and want its users, and their agents, to **search your docs without copying them** *(5.1.0, [packages that ship their own index](features.md#packages-that-ship-their-own-index))*.

**Look elsewhere when:**

- **you want code search.** foxx has no AST, no symbols and no call graph. Pair it with [Graphify](https://github.com/safishamsi/graphify) or another code-graph tool; foxx covers what you *wrote down*. See [foxx and Graphify](#foxx-and-graphify).
- **you want semantic matching out of the box.** Ranking is lexical. If your docs say "revert" and you ask "undo", use `--expand`, or teach it once with `foxx correct`.
- **you are building a chat feature into a product.** That is a vector store, an embedding model and a server, run for your end users at runtime. foxx is the developer-side index of a team's own documents, committed next to them. Different job; see the FAQ.

## FAQ

**Does foxx replace Graphify?**
No, and Graphify doesn't replace foxx. Graphify answers questions about the code; foxx answers questions about the playbook your team wrote down. Most teams with a coding agent want both. See [foxx and Graphify](#foxx-and-graphify).

**Do I need an AI to use foxx?**
No. foxx is built for AI coding agents first, and that is where most teams start. But no AI runs inside it, so the same index is a plain search engine with a terminal, a browser page, an editor plug-in and a library interface. Scripts and people are the second audience, and they need nothing extra.

**Is foxx a vector database, or a RAG stack?**
No, and it isn't trying to be. A vector store plus an embedding model is what you run behind a chat feature *inside* a product, serving end users at runtime. foxx is the index of the documents a team writes, committed with them and searched by the people and tools working on that repo. If you build a product chatbot later, foxx can be the thing that hands it cited, verified passages; it does not replace the chatbot's own stack.

**Does foxx call an AI model?**
No. No foxx path may call a model, and nothing in the maintenance path uses one. Your agent can generate enrichment through `foxx enrich`, and foxx validates it.

**Does my content get copied into the repo?**
No. The committed index holds statistics, not your documents' text. `answer` fetches the cited lines from the source at answer time.

**What stops a secret from reaching git?**
`.foxx/config/pii.toml` redacts matches before anything reaches the committed index, and foxx won't run without it ([SR-PII](../records/0148_pii.md)).

**Does it need the network?**
Only for commands you run on purpose, such as `foxx add <url>`, and they say so on stderr ([L5](../records/0007_LAW-5-offline-by-default.md)).

**How do teammates stay in sync?**
They pull. The index is plain JSONL in git, it merges with `foxx hooks`' merge driver, and a pull request shows exactly what changed.

**How big can it go?**
The design point is 10 000 documents, and that is a ceiling on what foxx measures and promises, not a target it merely reaches. Every published number was taken at or below it.
