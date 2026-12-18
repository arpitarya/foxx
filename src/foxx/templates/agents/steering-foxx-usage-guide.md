---
inclusion: auto
name: foxx-usage-guide
description: Running any foxx command in this repository - resolving the foxx binary when it reports not found, choosing between ask, find, answer, explain, graph and path, and reading --json instead of prose. Use before falling back to grep.
---

# Running Foxx

- **Resolve the command once per session:** `foxx --version`, then
  `uv run foxx --version`, then `./.venv/bin/foxx --version`, then
  `python -m foxx --version`. `command not found` on the first rung does not mean
  foxx is absent.
- **Never activate a virtualenv, change the shell's search path, or install
  anything** to make it run.
- **Prefer `--json` and branch on fields**, never on the wording.
- `ask`/`find` return documents; **only `answer` returns line ranges.**
- **Thin result = vocabulary gap.** Re-ask with the corpus's word, or add `--expand`
  — **text YOU write**, 2-3 sentences answering the question in the document's likely
  words, never a keyword list. Foxx cannot write it for you.
- If every rung fails, say which you tried, then say you fell back.

Full procedure: the `foxx-usage` skill.
