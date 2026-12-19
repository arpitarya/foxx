# foxx

<div align="center">

## The index for the playbook of how an AI agent should work.

**Write it down once. Every AI agent follows it.**<br>
No server · no API key · no model · zero dependencies · offline by default

**The companion to [Graphify](https://github.com/safishamsi/graphify):** Graphify answers questions about your code; foxx answers questions about how your team works.

[![PyPI](https://img.shields.io/pypi/v/foxx-engine?label=pypi&color=3b82f6)](https://pypi.org/project/foxx-engine/)
[![npm](https://img.shields.io/npm/v/foxx-engine?label=npm&color=3b82f6)](https://www.npmjs.com/package/foxx-engine)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-3b82f6)](https://pypi.org/project/foxx-engine/)
[![Node 22+](https://img.shields.io/badge/node-22%2B-3b82f6)](node/README.md)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-16a34a)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-16a34a)](LICENSE)

*foxx is pronounced "fox".*

[The playbook](#the-playbook) · [foxx + Graphify](#foxx--graphify) · [A week with the playbook](#a-week-with-the-playbook) · [How it was thought through](#how-it-was-thought-through) · [How to use it](#how-to-use-it) · [Learn more](#learn-more)

</div>

---

## The playbook

**Every team already has a playbook.** It is what you have written down about how work is done here:

- **decisions** — what we chose, and why;
- **rules** — what must always, or never, happen;
- **runbooks** — the steps, in order;
- **lessons** — what went wrong last time, and what we do now instead.

**foxx turns that playbook into something your AI agent reads before it acts.** It builds a small index of the playbook, commits it to your repository, and hands the agent the right page, with the exact lines, whenever a request needs one.

### Why a playbook, and not more skills

- **You don't need a skill or a custom agent for every job.** People chat with their agent the way they already do. foxx finds the page of the playbook that covers the request; the agent follows it and cites it.
- **Mistakes happen once.** When something goes wrong, someone writes the fix into the playbook, in plain words. From then on every agent finds that line before it acts, so the same mistake doesn't come back next week, in another clone, with another agent.
- **Your agent already knows how to do things.** What it doesn't know is *how you do them here*. That is the playbook, and foxx is its index.

### Why foxx is the index

- **Same question, same answer, on every machine.** No AI runs inside foxx. It is arithmetic over words, so the result is deterministic.
- **It lives in git, next to the code.** Clone the repo and you have the index. Nothing to host, no key, no server.
- **Every answer points to the page it came from**, and checks that the lines still say that today.
- **When the playbook is silent, foxx says so.** A confident wrong answer is worse than none.

### foxx + Graphify

**[Graphify](https://github.com/safishamsi/graphify) maps your code. foxx indexes your playbook. Run both.**

Your agent asks two kinds of question, and they need two kinds of index:

| The agent asks… | Ask | Because |
|---|---|---|
| *"What calls `charge()`? Where is retry handled?"* | **Graphify** | a knowledge graph of the code: symbols, calls, imports |
| *"How do we deploy payments? Why did we pick Postgres? What must never happen in a migration?"* | **foxx** | the page of the playbook that says so, quoted with its line numbers |
| *"Change the retry logic the way we agreed after the outage"* | **both** | Graphify finds the code; foxx finds the decision and the lesson |

- **They don't overlap, they meet.** Graphify reads the code's structure. foxx reads what your team *wrote down* and was never in the code.
- **Same habits.** Both are built from your repository, both run locally, both plug into Claude Code, Codex, Copilot and other agents, and both have an MCP server.
- **foxx adds what an answer about *rules* needs:** the exact lines, a check that they still say that today, and a plain *"the playbook is silent"* when nothing answers. No model runs inside foxx, so the answer is the same on every machine.

```bash
pip install foxx-engine && foxx setup && foxx ingest   # the playbook
uv tool install graphifyy && graphify install           # the code (see Graphify's README)
```

More in [foxx and Graphify](docs/why-foxx.md#foxx-and-graphify).

## A week with the playbook

A small shop platform keeps one runbook, `docs/runbooks/deploy-payments.md`. **Every output below is real**, from foxx run on that repository (trimmed only where marked or where a heading repeats).

### Monday — the agent follows the playbook

A developer types to their coding agent, in plain words:

> *"Deploy the payments service."*

There is no deploy skill and no deploy agent. The agent asks foxx first:

```console
$ foxx ask "deploy the payments service"
1.9958  Deploy the payments service  (docs/runbooks/deploy-payments.md)
        § Deploy the payments service
0.3779  Shop platform  (README.md)
```

It reads the top page, quoted from the source with its line numbers:

```console
$ foxx answer "how do I deploy the payments service"
# Deploy the payments service

1. Merge to `main` and wait for CI to go green.
2. Run `make deploy SERVICE=payments` from the release branch.
3. Watch the `payments-errors` dashboard for ten minutes.
4. If errors climb, run `make rollback SERVICE=payments`.

  -- docs/runbooks/deploy-payments.md:L1-L6 (sha 81e3568a58b5, current)
```

The agent runs those steps, in that order, and tells the developer which page it followed.

### Wednesday — something goes wrong, once

A release ships a database migration, and nobody clears the cache. Customers see stale prices for an hour.

**The fix is not a new skill, a new prompt or a new agent.** Someone adds one step to the runbook and commits it:

```markdown
3. If the release ran a database migration, clear the cache:
   `make cache-clear SERVICE=payments`. Skipping this served stale
   prices for an hour on 2026-12-09.
```

### Next week — another developer, another agent, the same request

> *"Deploy the payments service."*

foxx returns the same runbook, now with the new step:

```console
$ foxx answer "how do I deploy the payments service"
# Deploy the payments service

1. Merge to `main` and wait for CI to go green.
2. Run `make deploy SERVICE=payments` from the release branch.
3. If the release ran a database migration, clear the cache:
   `make cache-clear SERVICE=payments`. Skipping this served stale
   prices for an hour on 2026-12-09.
4. Watch the `payments-errors` dashboard for ten minutes.
5. If errors climb, run `make rollback SERVICE=payments`.

  -- docs/runbooks/deploy-payments.md:L1-L9 (sha b89795c9c002, current)
```

The agent clears the cache. **The mistake happened once.**

- **Other words find the same page.** *"Do we clear the cache after a migration?"* ranks the runbook first.
- **A question the playbook doesn't cover gets a refusal, not a guess:**

```console
$ foxx ask --band "kubernetes autoscaling limits"
No confident matches.
confidence: none - nothing in the index scored for this query.
```

### What happened, and what didn't

- **No skill was written, no agent was rebuilt, no prompt was tuned.**
- **Someone wrote three lines in the playbook**, and every agent that reads it is now better.
- **Every step an agent took traces to a line in a file, at a commit.** You can review it in a pull request like any other change.

## How it was thought through

- **Google doesn't store the web; it indexes it.** foxx does the same for a playbook. It notes which words are on which pages, commits that, and leaves the pages where they are.
- **The agent is the reader, so the index has to be honest.** It hands over evidence with line numbers, checks the lines are still current, and refuses when nothing answers.
- **Nothing inside foxx is AI**, so the answer can't drift between machines or between runs. That also means people, editors and CI can read the same index, for free.
- **The index is committed with the playbook.** When the playbook changes, the index changes in the same commit, and everyone who pulls gets both.

<p align="center">
  <img src="https://raw.githubusercontent.com/arpitarya/foxx/main/docs/architecture-high-level.png" alt="foxx in three boxes: your documents stay put, a small index is committed to git, queries return ranked, cited answers" width="820">
</p>

## How to use it

### Set it up

```bash
pip install foxx-engine           # Python ≥ 3.12 · Linux, macOS, Windows · zero deps
cd your-repo
foxx setup                        # writes .foxx/, foxx.toml and the agent files
foxx ingest                       # indexes README.md and docs/ by default
foxx ask "how do we roll back a release"
git add .foxx foxx.toml && git commit -m "Add foxx index"
```

Your teammates, their editors, your CI and their agents now get the same answers from a plain `git clone`.

> **No Python?** `npm install foxx-engine`, then `npx foxx find rollback` (Node ≥ 22). The Node reader ranks and answers; ingest is Python.

### Connect your agent

- **`foxx setup` writes the skills and instructions** for Claude Code, Codex, GitHub Copilot and Kiro, plus `AGENTS.md`. They teach the agent to search the playbook before it acts.
- **`foxx mcp` serves the index over MCP** (`foxx_search`, `foxx_passage`, `foxx_related`). The agent is the answerer; foxx is the evidence.
- **VS Code:** the [extension](vscode/README.md) registers `foxx mcp` for agent mode and adds search, link hovers and backlinks.

### Grow the playbook

| I want to… | Run |
|---|---|
| Add a folder, a file or a wiki page to the playbook | `foxx add <path-or-url>` |
| Re-index after a change (or on every commit) | `foxx ingest` · `foxx hooks` |
| Fix a wrong answer, for good | `foxx correct "<question>" <doc-that-answers-it>` |
| Rank pages for a question | `foxx ask "…"` (`--why` shows the working) |
| One answer, quoted from the source | `foxx answer "…"` |
| See it all in a browser | `foxx serve` |
| Check the setup | `foxx doctor` (read-only, offline) |

**Working in several git worktrees?** Each checkout answers for itself: your own
uncommitted edit wins in your own questions, and another worktree's unmerged
change appears under the answer in a *pending* lane — labelled, with the lines
that changed, never mixed into the results (`foxx worktrees` lists the checkouts;
`--no-pending` hides the lane). See [how foxx is used](docs/how-foxx-is-used.md).

**Every verb and flag** is in [`docs/commands.md`](docs/commands.md).

## Learn more

| | |
|---|---|
| [**Write a playbook**](docs/playbook.md) | what a playbook is, a suggested layout, how to write a page foxx finds, how a mistake becomes a line |
| [**Why foxx**](docs/why-foxx.md) | foxx in plain words, foxx vs grep, what is measured (failures included), who it's for, the FAQ |
| [**What foxx does**](docs/features.md) | who reads the index, setup in detail, agents, packages that ship their own index, the formats it reads, everyday commands |
| [**How foxx is used**](docs/how-foxx-is-used.md) | five short stories: the terminal, a pull request, a coding agent, a package, no AI at all |
| [**Commands**](docs/commands.md) | every verb and flag, generated from the code |
| [**Under the hood**](docs/under-the-hood.md) | architecture diagrams, the laws, security, roadmap, status, contributor reading order |
| [**The paper**](docs/paper/the-foxx-index-paper.md) | the architecture of record |

## Status

**`7.1.0` is the latest release** on PyPI and npm (`foxx-engine`). Every change is in [`CHANGELOG.md`](CHANGELOG.md).

⭐ **Star the repo** if foxx saved you, or your agent, from one confident wrong answer.

## Contributing

Issues and PRs are welcome, and **a bug report with a failing query is gold.** See [CONTRIBUTING.md](CONTRIBUTING.md), the [Code of Conduct](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md) for reporting security issues privately.

## License

[MIT](LICENSE). Free forever, with FOSS-only dependencies forever ([L2](records/0004_LAW-2-zero-cost.md)).
