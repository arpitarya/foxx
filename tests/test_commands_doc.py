"""Law L17 — every foxx command is documented, and the documentation is maintained.

[SR-LAW-17](../records/0019_LAW-17-the-docs-are-maintained.md). Four checks, each
the mechanical half of one decision:

1. `docs/commands.md` is exactly what `scripts/gen-commands.py` generates from
   the CLI that ships — so a verb or flag added, renamed or removed without
   regenerating it fails here.
2. Every verb has hand-written usage examples in the generator, and every
   example parses with the real CLI — so "how to use it" cannot go missing or
   go stale.
3. Every verb is placed in a reader's group — so a new verb is never filed in a
   catch-all.
4. The handbook's command tables name every verb — so the long-form guide
   cannot fall behind the CLI either.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import shlex
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "scripts" / "gen-commands.py"
HANDBOOK = ROOT / "docs" / "handbook.html"


def _gen():
    spec = importlib.util.spec_from_file_location("gen_commands", GEN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _verbs(gen) -> list[str]:
    return sorted(gen._subparsers(gen._parser()))


def test_commands_doc_is_generated_from_the_cli():
    gen = _gen()
    current = (ROOT / "docs" / "commands.md").read_text(encoding="utf-8")
    assert current == gen.render(), (
        "docs/commands.md does not match the CLI. Run `python scripts/gen-commands.py --write` "
        "in the same change that touched a verb or a flag (law L17)."
    )


def test_every_verb_has_examples_and_every_example_parses():
    gen = _gen()
    parser = gen._parser()
    verbs = _verbs(gen)
    missing = [v for v in verbs if not gen.EXAMPLES.get(v)]
    assert not missing, f"no usage examples for {missing} — add them to EXAMPLES in scripts/gen-commands.py (law L17)"
    stale = sorted(set(gen.EXAMPLES) - set(verbs))
    assert not stale, f"examples for verbs the CLI no longer has: {stale}"
    broken = []
    for verb, lines in gen.EXAMPLES.items():
        for line in lines:
            command = line.split("#", 1)[0].split(">", 1)[0].strip()
            argv = shlex.split(command)
            assert argv[:2] == ["foxx", verb], f"{line!r} is listed under `{verb}`"
            err = io.StringIO()
            try:
                with contextlib.redirect_stderr(err):
                    parser.parse_args(argv[1:])
            except SystemExit:
                broken.append(f"{line}  ->  {err.getvalue().strip().splitlines()[-1:]}")
    assert not broken, "examples the CLI rejects:\n" + "\n".join(broken)


def test_every_verb_is_placed_in_a_group():
    gen = _gen()
    placed = {v for _title, _blurb, verbs in gen.GROUPS for v in verbs}
    unplaced = sorted(set(_verbs(gen)) - placed)
    assert not unplaced, f"place {unplaced} in a group in scripts/gen-commands.py GROUPS (law L17)"


def test_the_handbook_names_every_verb():
    text = HANDBOOK.read_text(encoding="utf-8")
    missing = [v for v in _verbs(_gen()) if not re.search(r"<td><code>foxx " + re.escape(v) + r"\b", text)]
    assert not missing, (
        f"docs/handbook.html's command tables have no row for {missing}. Add one in the same "
        "change that added the verb (law L17)."
    )
