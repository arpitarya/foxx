# scripts/landing — this repository's landing engine

Run it as `scripts/land <command>` from the repository root (`scripts/land --help`).
Standard-library Python >= 3.9; nothing is installed.

**Where it came from.** This is lockmaster (renamed docketkit on 2026-11-17),
MIT-licensed, by Arpit Arya, copied in on 2026-12-31 so the repository needs no
outside tool: names changed (`docketkit` → `landing`, `dk/` → `land/`,
`docketkit.toml` → `landing.toml`, state in `.git/landing/`), `install` dropped
(the hooks are this repository's own files now). "SR-ARCHITECTURE decision N" in
the docstrings is the lockmaster repository's record it was written against.

**It is this repository's code now.** Change it here, with
`scripts/landing-tests/` (`python3 -m unittest discover -s scripts/landing-tests`).
