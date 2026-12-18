---
inclusion: fileMatch
fileMatchPattern: [".foxx/index/**", ".foxx/runtime/**", ".foxx/acquired/**"]
---

# Foxx index files - do not hand-edit

`.foxx/index/*.jsonl` is written by `foxx ingest` only. `.foxx/runtime/` is derived
and `.foxx/acquired/` holds fetched source bytes; both are gitignored.

- **Never edit, splice or reformat a shard.** Change the source, then run
  `foxx ingest`.
- **Merge conflict in a shard:** resolve the content conflicts, check out one
  side of each conflicted shard whole, then `foxx ingest` (skill `foxx-maintain`).
- **Never commit `.foxx/runtime/` or `.foxx/acquired/`**, and never ignore `.foxx/`
  wholesale.
- **Do not delete `.foxx/index/` to clear an error** when URL sources exist -
  those records cannot be rebuilt offline.
- `graph`, `explain` and `path` need `foxx build`.

Full procedure: the `foxx-index` skill.
