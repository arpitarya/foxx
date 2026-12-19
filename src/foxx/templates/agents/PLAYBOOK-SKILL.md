---
name: foxx-playbook
description: Start, grow or tidy a team's playbook — the decisions, rules, runbooks and lessons foxx indexes — and write pages foxx can find. Use when asked to "start a playbook", "write this down so agents follow it", "add a runbook / rule / decision for X", "turn this incident into a lesson", or "why can't foxx find our page on X". Writing pages changes COMMITTED files and what every agent is told, so write only when asked; otherwise propose the page.
---

# Writing a playbook for foxx

**A playbook is what a team has written down about how work is done here**:
**decisions** (what we chose, and why), **rules** (what must always or never
happen), **runbooks** (the steps, in order) and **lessons** (what went wrong, and
what we do now instead). foxx is its index: it hands an agent the one page that
covers a request. This skill is how to write those pages.

🔴 **Write pages only when a person asked.** A playbook page is committed and every
agent will follow it. When you notice a gap or a repeated mistake on your own,
**propose** the page — its path, title and the lines — and stop (§6).

Resolve the `foxx` command first — see the `foxx-usage` skill (`foxx` → `uv run foxx` → `./.venv/bin/foxx`, on Windows `.venv\Scripts\foxx.exe` → `python -m foxx`).

## 1 · Pick the job

| the ask | what to do |
|---|---|
| "start a playbook" | §2 then §3 — find what exists, collect, write five real pages |
| "add a runbook / rule / decision for X" | §2 (does one exist?) then §4 with that kind's template |
| "we keep getting X wrong" · after an incident | §5 — the fix goes into the page that should have prevented it |
| "foxx can't find our page on X" | §4's findability table, then §3 step 4 to prove it |
| "this decision changed" · "retire this page" | §7 |

## 2 · Search before you write

**A second page on the same job splits the ranking between two pages.** Always:

```bash
foxx ask "<the question the page would answer>" --json
foxx add            # no argument: prints what is indexed, changes nothing
```

- **A page already covers it** → edit that page. Do not create a sibling.
- **There is a playbook, in some layout** → follow its layout, its naming and its
  templates. **The layout belongs to the repository, not to this skill.**
- **There is none** → suggest the layout in §3, say it is a suggestion, and use
  whatever the person prefers. foxx needs **a path**, nothing else.

## 3 · Start one

1. **Collect, don't invent.** Ask for, or read: incident notes, review comments
   that repeat, questions answered twice, corrections the person keeps making to
   you. Each repeated correction is a page.
2. **Write five real pages first** — the most common runbook, the two or three
   rules people break, one lesson from the last incident. Never scaffold empty
   templates: an empty page is found and says nothing.
3. **Index it.** Pages under `docs/` are indexed by `foxx setup`'s defaults. Any
   other path: `foxx add <path>` once (the `foxx-sources` skill). Then
   `foxx ingest`.
4. **Prove each page is found.** Run the question a person would type,
   `foxx ask "<question>" --json`, and check the page is first. If it is not,
   **change the page's title and headings, never the question**.
5. **Commit the pages and `.foxx/` together**, when the person wants it committed.

**Suggested layout** (only when the repository has none):

```
docs/playbook/
  README.md       what is here, how to add a page
  decisions/      0001-use-postgres.md …
  rules/          deploys.md …
  runbooks/       deploy-payments.md …
  lessons/        2026-11-03-orders-table-lock.md …
  archive/        retired pages — `foxx add docs/playbook/archive --archived`
```

## 4 · Write a page foxx can find

foxx ranks by words, and where a word sits changes its weight. The shipped
defaults in `.foxx/config/tune.toml`:

| place | weight | write it so |
|---|---|---|
| headings | 3.0 | each heading is a task or a question: `## Roll back a deploy` |
| title | 2.0 | frontmatter `title:`, else the first heading, names the job. `aliases:`, `id:`, `doc_id:` also count as title — put the other names people use there |
| path | 1.5 | `runbooks/deploy-payments.md` — the path says the kind and the subject |
| body | 1.0 | the words people type, synonyms included: *deploy, release, ship* |
| tags | 1.0 | frontmatter `tags:` |
| link text | 1.0 | what OTHER pages call this one when they link to it counts for it — link related pages with descriptive text |

**Rules for every page:**

- **One job per page.** A page on deploy, rollback and on-call ranks second for all three.
- **A one-line why** under every rule. The reader handles the case the rule did not foresee.
- **Exact commands and paths**, and **how to check each step worked**.
- **Only what a capable agent would get wrong here.** No generic advice
  ("write tests", "clean code") — it is noise that pushes real pages down.
- **No secrets.** The page is committed.

**Templates.** Keep the headings; replace the words.

````markdown
---
title: Use Postgres for the orders service
tags: [database, orders]
---
# Use Postgres for the orders service
**Status:** accepted, <date>
## Why we decided
## What we chose
## What this means for you
````

````markdown
# Deploy rules
## Never deploy payments on a Friday
Why: nobody is on call for payments on Saturday.
Instead: deploy Monday to Thursday before 16:00.
````

````markdown
# Deploy the payments service
## Before you start
## Steps
1. `<exact command>`
   Check: <what proves it worked>
## Roll back
````

````markdown
# <What broke> (<date>)
## What happened
## What we do now
<the rule, and a link to the page that now holds it>
````

## 5 · A mistake becomes a line

When you or a person got something wrong and the person asks you to write it down:

1. **Find the page that should have prevented it** (§2). Add the line there — a
   rule, a step, a check. Only if no page covers it, create one.
2. **For an incident, also write a lesson page** that says what happened in two
   lines and links to the rule it produced.
3. `foxx ingest`, then prove the line is found (§3 step 4) with the question
   that would have been asked *before* the mistake.

## 6 · When nobody asked — propose, don't write

You noticed foxx was silent on a question, or the same correction twice. Say so
and offer the page; do not create it:

> foxx had no page on rotating the API keys (`foxx ask` returned no confident
> match), and I had to work it out from the scripts. Want me to write it down as
> `docs/playbook/runbooks/rotate-api-keys.md`? It would hold: <three lines>.

**If foxx served the wrong page and you cannot edit the right one** (a wiki page
someone else owns), the fix is `foxx correct` — the `foxx-correct` skill, also
propose-only.

## 7 · Keep it true

| the situation | do |
|---|---|
| a decision changed | write the new page with `supersedes: <repo-root path of the old page>` in its frontmatter |
| a page is dead but worth history | move it under an archived path (`foxx add <dir> --archived`); foxx labels it history |
| a page is wrong and not worth history | delete it — a wrong page that is found is worse than none |

**Never** leave two live pages that disagree. Read a result marked `archived` by
the `foxx-archived-results` policy.
