---
inclusion: fileMatch
fileMatchPattern: [".foxx/sources.yaml", ".foxx/config/formats.toml", ".foxx/.foxxignore"]
---

# Editing Foxx source lists

These files decide what Foxx indexes. They are committed, so an edit changes the
index every teammate clones.

- **Change them only when a human asked.** Prefer `foxx add` / `foxx remove` over a
  hand edit: they validate the entry and re-ingest.
- **`foxx remove X --dry-run` first** - it says whether it deletes an entry or adds
  an anchored `/X` exclusion to `.foxx/.foxxignore`.
- **`archived` is declared, never inferred** from a path or a title.
- **Exclusion lives only in `.foxx/.foxxignore`**, where `!path` RE-INCLUDES; `.foxx/sources.yaml` refuses a `!` entry.
- **A URL record commits a readable title and headings** for anyone who clones the repo. (`meta` used to control this and was removed in foxx 3.x; an entry still carrying it will not load.)
- After a hand edit, run `foxx ingest` and commit `.foxx/` in the same change.

Full procedure: the `foxx-sources` skill.
