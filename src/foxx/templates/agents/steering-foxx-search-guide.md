---
inclusion: auto
name: foxx-search-guide
description: Searching the Foxx index with foxx ask or foxx find - flags, the confidence band, --why ranking, -q fusion, --expand for vocabulary gaps, folder and phrase filters. Use when asked to search the docs, find where something is documented, or explain why a result ranked.
---

# Searching with foxx ask / foxx find

- **Run `foxx ask "<q>" --json --band`** when you will act on the result.
- **Band `none` (= `answerable: false`, the only refusing band): abstain.**
  `partial`: answer and name every term in `confidence.missing`, or retry with
  the corpus's own word or `--expand`. `weak`: a **signal, not a refusal** —
  the top two are near-tied, so read them and report candidates.
- **`--expand` text is YOURS to write, never foxx's.** 2-3 sentences in the
  document's words, not synonyms. `-q` is separate: real phrasings, RRF.
- **Scores compare only within one result list**; a fused (`-q`) score is a
  different quantity.
- `find` filters (`--under`, `--phrase`, `--all`, `--no-archived`) never add results - raise
  `--top`.
- A missing `confidence` key means you did not pass `--band`.

Full procedure: the `foxx-search` skill.
