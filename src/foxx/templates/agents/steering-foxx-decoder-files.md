---
inclusion: fileMatch
fileMatchPattern: [".foxx/decoders/**"]
---

# Editing a Foxx decoder

The files in `.foxx/decoders/` are this repository's own decoders: each runs
instead of the declared package's module of the same name (`.foxx/config/plugins.toml`).
They are committed and change which documents are indexed and how they rank.

- **Only when a human asked for this decoder change.** Never as a side effect.
- **Contract:** `EXTENSIONS` (lowercase, with the dot) and
  `decode(raw: bytes, rel_path: str) -> str | None`.
- **Return Markdown**, so headings land in their weighted field; return `None`
  when a model must read the file; **never raise** on malformed input.
- **Deterministic and offline:** no clock, no unordered iteration, no socket,
  nothing written to disk.
- One extension, one decoder - check `EXTENSIONS` in the others first.
- A decoder change moves no source bytes: run `foxx ingest --full` to see it.

Full procedure: the `foxx-decoder` skill.
