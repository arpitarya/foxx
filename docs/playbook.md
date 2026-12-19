---
type: Guide
description: "What a playbook is and how to start one — the four kinds of page, a suggested layout (any layout works: foxx only needs a path), how to write a page foxx can find, how it grows after a mistake, and a section for AI agents that are asked to write one."
---

# Write a playbook

> **foxx** is pronounced **"fox"**. It is the index for the playbook of how an AI agent should work.

foxx is the index. This page is about the thing it indexes: **the playbook**. Most teams have never written one on purpose, so this page says what one is, how to start one in an afternoon, and how to write pages that foxx finds. The [`foxx-playbook`](../src/foxx/templates/agents/PLAYBOOK-SKILL.md) skill teaches an AI agent the same steps.

## For humans

### What a playbook is

**A playbook is what your team has written down about how work is done here.** It is not a wiki of everything you know. It holds the things a capable newcomer, human or AI, would get wrong without being told.

It has four kinds of page:

| kind | answers | example |
|---|---|---|
| **decision** | *what did we choose, and why?* | "We use Postgres, not DynamoDB, because…" |
| **rule** | *what must always, or never, happen?* | "Never deploy payments on a Friday." |
| **runbook** | *what are the steps, in order?* | "Deploy the payments service." |
| **lesson** | *what went wrong, and what do we do now instead?* | "The 3 Nov migration locked the orders table. Run migrations with `--lock-timeout 5s`." |

**The test for whether a line belongs:** would an agent that already knows how to code still get this wrong in *your* repository? If yes, write it down. If any competent engineer would do it anyway ("write tests", "use clear names"), leave it out. It is noise that pushes the useful pages down.

**Why it is not a pile of skills or a long `AGENTS.md`.** An instruction file is read on every request, so every line costs context whether it applies or not, and published studies of those files find mixed effects on task success ([AAIF, *Writing an effective AGENTS.md*](https://aaif.io/blog/writing-an-effective-agents-md)). A playbook is read **on demand**: foxx hands the agent the one page that covers the request, with the exact lines. So it can grow to hundreds of pages without slowing anyone down. Keep `AGENTS.md` short, and let it point at the playbook.

### Where the idea comes from

None of this is new. It borrows from four well-tested practices:

- **Decision records** — Michael Nygard's architecture decision records (context, decision, consequences), now common practice ([Martin Fowler](https://www.martinfowler.com/bliki/ArchitectureDecisionRecord.html)).
- **Runbooks** — the on-call steps of operations teams: exact commands, in order, with how to check each one worked.
- **Handbook-first** — GitLab's rule that a process is written down before it is followed, and the written page is the source of truth ([GitLab handbook](https://handbook.gitlab.com/handbook/company/culture/all-remote/handbook-first/)).
- **Diátaxis** — the idea that a how-to page and an explanation page are different things and should not be mixed ([diataxis.fr](https://www.diataxis.fr/start-here/)). A runbook is a how-to; a decision is an explanation.

What is new is the reader. The page is written so that an AI agent, finding it by search, can follow it without asking.

### foxx needs a path, nothing else

**There is no required layout.** foxx indexes whatever paths are listed in `.foxx/sources.yaml`, and `foxx setup` lists `README.md` and `docs/` by default. So:

- **Pages under `docs/` are indexed already.** Put the playbook at `docs/playbook/` and there is nothing to configure.
- **Somewhere else?** Run `foxx add <path>` once. A wiki page works too: `foxx add <url>`.
- **One big file, a folder per team, Confluence, plain text** — all fine. Markdown and plain text are read built in; other formats need a declared decoder package ([what foxx can read](features.md#what-it-can-read)).

### A suggested layout

This is a suggestion, not a requirement. It works because each kind of page has its own folder, so the path itself tells foxx (and the reader) what kind of page it is.

```
docs/playbook/
  README.md          what is here and how to add a page
  decisions/         0001-use-postgres.md, 0002-one-repo.md, …
  rules/             deploys.md, secrets.md, …
  runbooks/          deploy-payments.md, rotate-api-keys.md, …
  lessons/           2026-11-03-orders-table-lock.md, …
  archive/           retired pages, indexed as history
```

### Start one in an afternoon

1. **Collect, don't invent.** Read the last month of incident notes, review comments that repeat, Slack threads that answer the same question twice, and the corrections you keep making to your AI agent. Each repeated correction is a page.
2. **Write five pages first**: one runbook for the thing you do most often, the two or three rules people break, and one lesson from your last incident. Five real pages beat fifty empty templates.
3. **Index it.** `foxx ingest` (or `foxx add docs/playbook` if it lives outside `docs/`).
4. **Check each page can be found.** Ask the question someone would actually type: `foxx ask "how do I deploy payments"`. If the page is not first, rewrite its title and headings in the words of the question (next section), not the other way round.
5. **Commit the pages and `.foxx/` together**, so everyone who pulls gets both.
6. **Point `AGENTS.md` at it** in one line. `foxx setup` already writes the instructions that make agents search before they act.

### Write a page foxx can find

foxx ranks by the words in a page, and some places count more than others. These weights are the shipped defaults in `.foxx/config/tune.toml`:

| place | weight | what to do |
|---|---|---|
| **headings** | 3.0 | Phrase headings as the task or question: `## Roll back a deploy`, not `## Procedure 2`. |
| **title** | 2.0 | The frontmatter `title:`, else the first heading. Name the job: *Deploy the payments service*. `id:`, `doc_id:` and `aliases:` in frontmatter count as title too — put the other names people use there. |
| **path** | 1.5 | `runbooks/deploy-payments.md` says two useful words for free. |
| **body** | 1.0 | Use the words people will type, including the synonyms: *deploy*, *release*, *ship*. |
| **tags** | 1.0 | Frontmatter `tags:` are indexed like extra words about the page. |
| **link text** | 1.0 | What *other* pages call this one when they link to it also counts for it. Link related pages to each other with descriptive text. |

And a few habits:

- **One job per page.** A page that covers deploy, rollback and on-call ranks second for all three. Split it.
- **Say why, in one line.** "Never deploy on Friday — nobody is on call on Saturday." An agent that knows the reason handles the case the rule did not foresee.
- **Write exact commands and paths**, not "run the tests". The agent copies what is there.
- **Say what done looks like**: the check that proves the step worked.
- **No secrets, ever.** The pages are committed. foxx redacts what `.foxx/config/pii.toml` describes, but the page should not need it.

### Page templates

**Decision** (`decisions/0001-use-postgres.md`)

```markdown
---
title: Use Postgres for the orders service
tags: [database, orders]
---
# Use Postgres for the orders service

**Status:** accepted, 2026-11-20

## Why we decided
What forced the choice, in two or three lines.

## What we chose
One paragraph.

## What this means for you
What an engineer or agent must now do, or must not do.
```

**Rule** (`rules/deploys.md`)

```markdown
# Deploy rules

## Never deploy payments on a Friday
Why: nobody is on call for payments on Saturday.
Instead: deploy Monday to Thursday before 16:00.
```

**Runbook** (`runbooks/deploy-payments.md`)

```markdown
# Deploy the payments service

## Before you start
- You need: the `deploy` role, a green `main`.

## Steps
1. `make release SERVICE=payments`
   Check: the dashboard shows the new version within 5 minutes.
2. …

## Roll back
1. `make rollback SERVICE=payments`
```

**Lesson** (`lessons/2026-11-03-orders-table-lock.md`)

```markdown
# Migrations locked the orders table (3 Nov 2026)

## What happened
Two lines.

## What we do now
Run every migration with `--lock-timeout 5s`.
The rule now lives in rules/migrations.md.
```

### How it grows: a mistake becomes a line

**The playbook is never finished, and that is the point.** When an agent or a person gets something wrong:

1. **Fix the work.**
2. **Write the fix into the page that should have prevented it**, in plain words: a new rule line, a new step, or a short lesson page that links to the rule. If no page covers it, create one.
3. **Re-index and commit** (`foxx ingest`, or let `foxx hooks` do it on every commit).

From then on every agent finds that line before it acts. The mistake happens once.

**If foxx served the wrong page** for a question and you can edit the right page, change its title or headings first. If you cannot edit it (a wiki page someone else owns), `foxx correct "<question>" <page>` writes the question onto it.

### Keep it true

- **Replace, don't pile up.** When a decision changes, write the new page and add `supersedes: docs/playbook/decisions/0001-use-postgres.md` to its frontmatter (the path is from the repository root, not from the page). foxx records the link, so an agent that finds the old page learns it was replaced.
- **Retire to `archive/`.** Move dead pages there and mark the folder once: `foxx add docs/playbook/archive --archived`. foxx still finds them, labelled as history, never as the current rule.
- **Delete what is wrong and not worth history.** A wrong page that is found is worse than no page.
- **When the playbook is silent, foxx says so.** That refusal is a signal: someone just asked a question the playbook does not cover. Write that page.

## For AI agents

**Use the `foxx-playbook` skill when you are asked to start a playbook, add a page to one, or write a lesson after a mistake.** It holds the full procedure. The short version:

- **Writing playbook pages changes committed files and what every agent is told.** Write only when a person asked. When you notice a gap or a repeated mistake on your own, **propose** the page (its path, title and the lines) and let them say yes.
- **Search before writing.** `foxx ask "<the question the page answers>" --json`. If a page already covers it, edit that page instead of creating a second one.
- **Pick the kind** — decision, rule, runbook or lesson — and use the repository's existing layout. Only suggest the layout above when there is none.
- **Write for search**: headings and title in the words a person would type, one job per page, exact commands, a one-line *why*, no secrets.
- **Make it findable, then prove it.** If the path is not indexed yet, `foxx add <path>`; then `foxx ingest`; then run the question again and check the new page is first. If it is not, change the title or headings, not the question.
- **Commit the pages and `.foxx/` together** when the person wants it committed.
- **Never fill a playbook with generic advice** ("write clean code"). Every line must be something you would have got wrong here without it.
