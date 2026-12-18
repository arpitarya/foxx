---
type: Guide
description: "What foxx does, in full — what an answer looks like, who reads the index and how, setup in detail, connecting coding agents, packages that ship their own index, what formats foxx reads, and the everyday commands. Moved out of the README on 2026-12-16 (Arpit's ruling, SR-WORK-DOCS decision 15)."
---

# What foxx does

> **foxx** is pronounced **"fox"**. It is the index for the playbook of how an AI agent should work.

The [README](../README.md) shows the shortest path from install to a cited answer. This page is everything around it. Every verb and flag is in [`commands.md`](commands.md), which is generated and always current (law L17).

## What an answer looks like

Google does not store the web. It builds an **index** of the web, and the index is what you search.

foxx does the same for the documents your team writes: ADRs, runbooks, specs, wiki pages, the PDF someone attached to a ticket in 2023. It builds a small index, **commits it to your repository**, and from then on anyone who clones the repo searches the same thing and gets the same answer. **The primary searcher is your AI coding agent**, which gets evidence it must cite and a refusal when the docs are silent. Because nothing inside foxx is AI, the same index also serves a person at a terminal, an editor, and a script in CI, for free.

```console
$ foxx answer "how do I roll back a release"
# Deploying and rolling back

To roll back a bad release, run `make rollback` from the release branch.
The previous image tag is kept for 7 days.

Deploys go out from `main` every weekday at 10:00.

  -- docs/deploy.md:L1-L6 (sha 6155f9c4ddf7, current)

$ foxx ask --band "kubernetes autoscaling limits"
No confident matches.
confidence: none - nothing in the index scored for this query.
```

- **The first answer** quotes the exact lines it came from and **checks that they still say that today**.
- **The second one refuses.** Your docs don't cover the question, and a confident wrong answer is worse than none.

**Edit the source, and the same answer tells you:**

```console
$ foxx answer "how do I roll back a release"
note: 1 source(s) changed: docs/deploy.md.
…
  -- docs/deploy.md:L1-L7 (sha a76c0744a2dc, stale)
```

<p align="center">
  <img src="https://raw.githubusercontent.com/arpitarya/foxx/main/docs/architecture-high-level.png" alt="foxx in three boxes: your documents stay put, a small index is committed to git, queries return ranked, cited answers" width="820">
</p>

## Who searches it

The same index, five ways in. **The coding agent is the primary one**; the other four come free, because an index that is only arithmetic can be read by anything. None of them needs a server.

| who | how | what they get |
|---|---|---|
| **Your AI coding agent** *(primary)* | `foxx setup` writes the skills; `foxx mcp` serves the index | evidence it must cite, and a refusal when the docs are silent, so it stops inventing |
| **Your agent, in a package you depend on** *(5.1.0)* | the package ships its own index; you pin it | one query over your docs **and** the docs of every pinned package, read in place |
| **You, at the terminal** | `foxx ask`, `foxx answer`, `foxx find` | ranked documents, or one answer quoted from the source with a current/stale verdict |
| **You, in a browser or editor** | `foxx serve`, `foxx lsp`, the VS Code extension | a local search page that shows *why* each document ranked; search, link hovers and backlinks in the editor |
| **CI and scripts** | `foxx find --json`, `foxx verify`, `foxx doctor` | file paths to pipe, a receipt checked against the tree, a read-only health check |

The longer version, as five short stories, is [**How foxx is used**](how-foxx-is-used.md).

## Setting up, in detail

```bash
pip install foxx-engine           # Python ≥ 3.12 · Linux, macOS, Windows · zero deps
cd your-repo
foxx setup                        # writes .foxx/, foxx.toml, the agent files; prints one pip install line if your docs need decoders
foxx ingest                       # indexes README.md and docs/ by default
foxx ask "how do we roll back a release"
git add .foxx foxx.toml && git commit -m "Add foxx index"
```

That's it. Your teammates, their editors, your CI and their agents now get the same answers from a plain `git clone`.

- **What gets indexed** is listed in `.foxx/sources.yaml` (`README.md` and `docs` to start). Anything you don't want indexed goes in `.foxx/.foxxignore`.
- **A document you want indexed but never shown** goes under `off:` in `.foxx/sources.yaml` — `foxx add docs/salary.md --off`, or `--off-for '*@contractor.com'` / `--off-unless '*@corp.com'` to follow the asker's git email. It stays in the index, is never shown, cited or linked from on any surface, and moves no other document's score. ⚠ **It hides; it does not lock** — the file is still in the repository and anyone can change their git email. It is not access control.
- **`foxx ingest`** reports what it did: `ingested 3 docs (3 changed, 0 carried forward), 0 not indexed, 0 skipped, 3 shards written`.
- **`foxx doctor`** checks the setup. It's read-only and offline.

> **No Python on the machine?** Install the single-file, zero-dependency Node reader from npm: `npm install foxx-engine`, then `npx foxx find rollback` (Node ≥ 22; the package's `bin` is `foxx`). The Node reader ranks and answers; ingest is Python. A repository pins it by listing `foxx` in its own `package.json`.

> **A machine that only reads, or only writes?** foxx ships as four packages on one version. `foxx-engine` is all of them. `foxx-reader` ranks and answers, `foxx-writer` ingests and keeps the index current, and `foxx-core` is what both share. A verb from a package you didn't install is refused by name.

> **Prefer a library?**
> ```python
> from foxx import open as foxx_open
> foxx_open(".").ask("how do we roll back a release")
> ```

## Plug it into your coding agent

```bash
foxx setup        # skills + instructions for Claude Code, Codex, Copilot, Kiro, plus AGENTS.md
foxx mcp          # MCP over stdio: foxx_search, foxx_passage, foxx_related
foxx lsp          # LSP over stdio: search, link hovers, backlinks, archived-link warnings
foxx llms --full  # an llms-full.txt of the corpus, to stdout
```

**VS Code:** install the `.vsix` from the [latest release](https://github.com/arpitarya/foxx/releases/latest) with `code --install-extension foxx-<version>.vsix`. It registers `foxx mcp` for agent mode automatically and runs `foxx lsp`, so there's no `mcp.json` to write ([`vscode/`](../vscode/README.md) · [SR-VSCODE](../records/0164_vscode.md)).

- **The instructions teach the agent to search the index before grepping**, to read the JSON rather than the prose, and to treat an archived document as history rather than as the current design.
- **There's deliberately no `answer` tool over MCP.** The agent is the answerer; foxx is the evidence ([SR-AGENT-POLICY](../records/0132_agent-policy.md) · [SR-MCP](../records/0136_mcp.md)).
- **Turn the agent files off** with `[agents] install = []` in `foxx.toml`, or with `foxx setup --no-agents`.

## Packages that ship their own index

> **Released in 5.1.0** ([SR-PKG-INDEX](../records/0166_pkg-index.md)).

A library's documentation is a corpus too, and today every consumer who wants to search it has to index it themselves. Since 5.1.0, the **package author** does it once:

1. The author runs `foxx ingest` over the package's docs and `foxx pack` to produce a small index segment, and ships it inside the npm tarball or the wheel ([the recipe](publish-an-index-package.md)).
2. The consumer pins it with one row in `.foxx/config/plugins.toml`, by name, version and digest.
3. **One query searches the repo's own index and every pinned package's**, ranked once on word statistics summed across all of them; `foxx ask --scope repo|packages|all` (and `scope` on `foxx_search`) narrows it when a large package crowds the top of the list. A hit names its package, and the passage is read **in place** inside the installed package. Nothing is copied; nothing is re-ingested.

Take [sheetpane](https://github.com/arpitarya/sheetpane), two web components that view, edit and review `.xlsx` and `.csv` files inside any web page. Once its CI packs an index (it does not yet), an app that depends on it can ask *"does sheetpane support formulas"* and get the line from sheetpane's own docs that says it doesn't, next to the hit from the app's own ADR that says why it was chosen anyway. The first consumer is [codelaw](https://github.com/arpitarya/codelaw)'s rule packs: the spike that gated the design put the right rule in the top five for **19 of 20** plain-words questions, against a bar of 16 ([run](../work/regression/2026-10-25-w298-step1-codelaw-rules/report.md)).

The 10 000-document design point counts the merged corpus, repo plus every pinned segment, and `foxx doctor` reports the sum.

## What it can read

- **Built in:** Markdown and plain text.
- **Through declared decoder packages:** reStructuredText, AsciiDoc, Org · PDF, Word, PowerPoint, Excel, CSV/TSV · JSON, JSONL, YAML, TOML, INI, XML, RTF · HTML, email, draw.io, SVG · images (via your agent, `foxx enrich`).
- **Web pages and wikis:** `foxx add <url>`, over plain HTTP or through the session your **signed-in Chrome** already holds, so internal wikis work too.

Since 5.0, only the engine is mandatory. Every other format is read by a `foxx-decoder-*` or `foxx-fetcher-*` package that **your repository declares** in the committed `.foxx/config/plugins.toml`, pinned to one version and digest; `foxx setup` scans your sources, writes the declaration and prints the one `pip install` line. A package nobody declared never runs ([SR-PLUGINS](../records/0165_plugins.md), [SR-DECODE](../records/0139_decode.md), [SR-FETCHER](../records/0117_fetcher.md)).

## Everyday commands

| I want to… | Run |
|---|---|
| Rank documents for a question | `foxx ask "…"` |
| One answer, quoted from the source | `foxx answer "…"` |
| Just file paths, for piping | `foxx find "…"` |
| Know why something ranked, or how sure foxx is | `foxx ask --why "…"` · `foxx ask --band "…"` |
| Machine-readable output | add `--json` |
| Index another folder, file or URL | `foxx add <path-or-url>` |
| Re-index after changes | `foxx ingest` (or `foxx hooks` to do it on every commit) |
| Fix a wrong answer, durably | `foxx correct "<question>" <doc-that-answers-it>` |
| Follow links between docs | `foxx explain <doc>` · `foxx graph "…"` · `foxx path <a> <b>` |
| Find duplicate, unreachable or boilerplate docs | `foxx inspect` |
| Keep IDs whole (`RF 118` = `RF-118`) | `foxx identifiers` |
| List what is in the index, one line per document | `foxx register` (`--json` for scripts) |
| See it all in a browser | `foxx serve`: Ask, Answer, Documents, Words, Index, Identifiers |
| Check the setup | `foxx doctor` (read-only, offline) |

`foxx ask --why` shows its working:

```console
$ foxx ask --why "how many times do we retry a card"
[why] reachable 3 -> window 2 -> placed 2 -> answered 1 (cut at 0.4903)
       #1 docs/adr-007-retries.md 2.7167  matched retry,card  absent many,times,do
       #2 README.md 0.4903  matched card  absent many,times,do,retry
```

Full surface: `foxx --help` and [SR-CLI](../records/0101_cli-surface.md).
