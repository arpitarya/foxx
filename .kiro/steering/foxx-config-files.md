---
inclusion: fileMatch
fileMatchPattern: ["foxx.toml", ".foxx/config/tune.toml", ".foxx/config/output.toml"]
---

# Editing Foxx configuration

`foxx.toml`, `.foxx/config/tune.toml` and `.foxx/config/output.toml` are committed: an edit
changes ranking or output for everyone.

- **Only when a human asked for that change.**
- **Never redirect `foxx tune` or `foxx output` over an existing file** - they
  print engine defaults and would erase this repo's choices.
- **Ranking and index-limit keys belong in `.foxx/config/tune.toml`**; an unknown key in
  `foxx.toml` is silently ignored.
- **Judge a tuning change per query, by rank**, against expectations written
  down before the edit - never by one query or an average score.
- **`[index]` in tune.toml re-extracts the whole committed index.**
- Check both with `foxx doctor --json` - the `foxx.toml loads` and
  `tune.toml loads` rows. Restart `foxx mcp` after editing `[mcp]`.

Full procedure: the `foxx-config` skill.
