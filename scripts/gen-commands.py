#!/usr/bin/env python3
"""Generate `docs/commands.md` — every fux command, from the CLI itself.

**Why generated.** Law [L17](../records/0019_LAW-17-the-docs-are-maintained.md)
says the command documentation is always maintained. A hand-written list of
verbs and flags drifts the first time a session adds a flag and forgets the
doc; a list *generated from the parser the CLI actually runs* cannot. So the
facts — which verbs exist, their arguments, every flag and its help text — come
from `fux.cli.build_parser()`, and the only hand-written parts are the page's
opening and the one-line *how it works* pointer, which live in this file.

[`tests/test_commands_doc.py`](../tests/test_commands_doc.py) holds
`docs/commands.md` byte-equal to this generator, and every landing rebuilds it
(`lockmaster.toml [generated]`), so the page on `main` always matches the CLI
on `main`.

Usage::

    python scripts/gen-commands.py --write   # regenerate docs/commands.md
    python scripts/gen-commands.py --check   # exit 1 if it is stale (the test runs this)

Deterministic (L4): verbs are sorted by name, flags keep the parser's order,
and nothing reads a clock or a path outside the repo.
"""

from __future__ import annotations

import argparse
import difflib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "docs" / "commands.md"

#: Which section a verb belongs to — the reader's grouping, not the parser's.
#: A verb missing from here lands under "Other", and the test fails until it is
#: placed, so a new verb is never silently filed in a catch-all.
GROUPS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("Set up a repository", "Create the `.fux/` files, check health, and print the defaults you may paste into config.",
     ("setup", "doctor", "tune", "output", "observers", "hooks")),
    ("Say what to index", "Add or remove sources, build the index, and see what it holds.",
     ("add", "remove", "ingest", "build", "register", "identifiers", "inspect", "worktrees")),
    ("Ask questions", "Search the index and get ranked, cited answers.",
     ("ask", "lexical", "find", "answer", "verify")),
    ("Explore links between documents", "Follow the edges the index records between documents.",
     ("explain", "graph", "path")),
    ("Improve answers", "Teach fux the words people ask with, and plan enrichment.",
     ("correct", "enrich")),
    ("Serve fux to tools and agents", "Expose the index to coding agents, editors, browsers and llms.txt readers.",
     ("mcp", "lsp", "serve", "llms", "daemon")),
    ("Share an index", "Ship this repository's index inside a package, for other repositories to pin.",
     ("pack",)),
)

#: How each command is used — one or more example lines, hand-written. Every
#: verb the CLI has must have an entry: `tests/test_commands_doc.py` fails on a
#: verb without one, which is what keeps "how to use it" from going missing
#: when a verb is added.
EXAMPLES: dict[str, tuple[str, ...]] = {
    "setup": ("fux setup", "fux setup --no-agents --no-hooks"),
    "doctor": ("fux doctor", "fux doctor --fix", "fux doctor --json"),
    "tune": ("fux tune > /tmp/tune.toml   # compare with .fux/config/tune.toml",),
    "output": ("fux output   # the output defaults, to paste into .fux/config/output.toml",),
    "observers": ("fux observers init",),
    "hooks": ("fux hooks", "fux hooks --status", "fux hooks --uninstall"),
    "add": (
        "fux add docs",
        "fux add https://wiki.example.com/runbook --http",
        "fux add docs/old-runbook.md --off",
        "fux add            # list everything that is indexed",
    ),
    "remove": ("fux remove docs/drafts", "fux remove docs/drafts --dry-run"),
    "ingest": ("fux ingest", "fux ingest --check", "fux ingest --no-fetch", "fux ingest --list-skipped"),
    "build": ("fux build   # rebuild the derived accelerator after an ingest",),
    "register": ("fux register", "fux register --json"),
    "worktrees": (
        "fux worktrees",
        "fux worktrees --json",
        "fux worktrees add ../fux-hotfix",
        "fux worktrees add ~/fux-worktrees --dir",
        "fux worktrees remove ../fux-hotfix",
    ),
    "identifiers": ("fux identifiers", "fux identifiers --write"),
    "inspect": ("fux inspect", "fux inspect --json --top 20"),
    "ask": (
        'fux ask "how do I rotate the API keys?"',
        'fux ask "rotate keys" -q "key rotation runbook" --top 10',
        'fux ask "who owns billing?" --why',
        'fux ask "fees schedule" --scope packages',
    ),
    "lexical": ('fux lexical "rotate keys"   # the words-only baseline, same output shape as ask',),
    "find": ('fux find "rate limits"', 'fux find "rate limits" --under docs/api --top 3'),
    "answer": ('fux answer "what is the refund window?"', 'fux answer "refund window" --receipt --json > receipt.json'),
    "verify": ("fux verify receipt.json", "fux verify receipt.json --rerun"),
    "explain": ("fux explain docs/runbooks/oncall.md",),
    "graph": ('fux graph "oncall escalation"', 'fux graph "oncall" --max-hops 2 --json'),
    "path": ("fux path docs/a.md docs/b.md", "fux path docs/a.md docs/b.md --hops 3"),
    "correct": (
        'fux correct "how do I get prod access?" docs/access/production.md',
        "fux correct --list",
    ),
    "enrich": ("fux enrich --plan", "fux enrich --check"),
    "mcp": ("fux mcp   # register this as an MCP server in your coding agent",),
    "lsp": ("fux lsp   # run by the VS Code extension; any LSP client can start it",),
    "serve": ("fux serve --open", "fux serve --port 8765"),
    "llms": ("fux llms > llms.txt", "fux llms --full > llms-full.txt"),
    "daemon": ("fux daemon start", "fux daemon status", "fux daemon stop"),
    "pack": ("fux pack dist/fees-index --content fees-docs@2.3.0",),
}

#: Flags documented once, at the top, instead of on every command.
COMMON_HELP = {
    "--json": "machine-readable output (JSON) instead of text, where the command offers it",
    "--no-output-config": "ignore .fux/config/output.toml and use the template `fux setup` writes",
}

HEADER = """---
type: Reference
description: "Every fux command — what it does, its arguments and every flag — generated from the CLI itself by scripts/gen-commands.py, so it always matches the code (law L17)."
---

<!-- GENERATED by scripts/gen-commands.py from fux.cli.build_parser(). Do not edit by hand:
     change the CLI (or the hand-written text in the generator), then run
     `python scripts/gen-commands.py --write`. tests/test_commands_doc.py holds it equal. -->

# fux commands

> **fux** is pronounced **"fox"**. It is the index for the playbook of how an AI agent should work.

**Every command fux has, generated from the CLI itself** — so this page always
matches the code ([law L17](../records/0019_LAW-17-the-docs-are-maintained.md)).
For *why* each command exists and how the pieces fit, read the
[handbook](handbook.html); for five worked stories, read
[how fux is used](how-fux-is-used.md).

## How fux works, in one paragraph

fux ranks your documentation from **a small index committed to git** — words
and statistics, never the documents' text. A question is ranked in that index;
the best documents are then **fetched from where they live** (this repository,
a URL, an installed package) and re-scored on their current bytes, and the
answer cites each one with a freshness verdict. Nothing calls a model, nothing
goes to the network unless you configured a URL source, and the same index,
config and question always give the same answer.

```text
  fux add / fux ingest  -->  .fux/index/ (committed)  -->  fux ask "question"
                                                             |
                                    fetch the top documents from their source
                                                             |
                                          ranked, cited, freshness-checked answer
```

## Flags every command takes

"""


def _parser() -> argparse.ArgumentParser:
    from fux import cli  # noqa: PLC0415 — the import is the point: the CLI is the source

    return cli.build_parser()


def _subparsers(parser: argparse.ArgumentParser) -> dict[str, argparse.ArgumentParser]:
    for action in parser._actions:  # noqa: SLF001 — argparse exposes no public walk
        if isinstance(action, argparse._SubParsersAction):  # noqa: SLF001
            return dict(action.choices)
    raise SystemExit("gen-commands: the fux parser has no subcommands")


def _help_of(parser: argparse.ArgumentParser, verb: str) -> str:
    for action in parser._actions:  # noqa: SLF001
        if isinstance(action, argparse._SubParsersAction):  # noqa: SLF001
            for choice in action._choices_actions:  # noqa: SLF001
                if choice.dest == verb:
                    return " ".join((choice.help or "").split())
    return ""


def _clean(text: str | None, action: argparse.Action | None = None) -> str:
    text = " ".join((text or "").split())
    if action is not None and "%(" in text:
        try:
            text = text % {**vars(action), "prog": "fux"}
        except (KeyError, TypeError, ValueError):
            pass
    return text.replace("|", "\\|")


def _usage(name: str, sub: argparse.ArgumentParser) -> str:
    parts = [f"fux {name}"]
    for action in sub._actions:  # noqa: SLF001
        if action.option_strings or isinstance(action, argparse._HelpAction):  # noqa: SLF001
            continue
        metavar = action.metavar or action.dest
        if action.choices:
            metavar = "|".join(str(c) for c in action.choices)
        token = f"<{metavar}>"
        if action.nargs in ("?", "*"):
            token = f"[{metavar}]"
        parts.append(token)
    return " ".join(parts)


def _flag_rows(sub: argparse.ArgumentParser, common: set[str]) -> list[str]:
    rows = []
    for action in sub._actions:  # noqa: SLF001
        if isinstance(action, argparse._HelpAction) or not action.option_strings:  # noqa: SLF001
            continue
        longs = [o for o in action.option_strings if o.startswith("--")]
        if longs and longs[0] in common:
            continue
        if action.help == argparse.SUPPRESS:
            continue
        spelled = ", ".join(f"`{o}`" for o in action.option_strings)
        if action.nargs != 0 and not isinstance(action, (argparse._StoreTrueAction, argparse._StoreFalseAction, argparse._StoreConstAction, argparse._CountAction)):  # noqa: SLF001
            meta = action.metavar or (action.dest.upper() if action.choices is None else "{" + ",".join(map(str, action.choices)) + "}")
            spelled += f" `{meta}`"
        rows.append(f"| {spelled} | {_clean(action.help, action)} |")
    return rows


def _arg_rows(sub: argparse.ArgumentParser) -> list[str]:
    rows = []
    for action in sub._actions:  # noqa: SLF001
        if action.option_strings or isinstance(action, argparse._HelpAction):  # noqa: SLF001
            continue
        name = action.metavar or action.dest
        need = "optional" if action.nargs in ("?", "*") else "required"
        choices = f" One of: {', '.join(f'`{c}`' for c in action.choices)}." if action.choices else ""
        help_text = _clean(action.help, action)
        if choices and help_text and not help_text.endswith("."):
            help_text += "."
        rows.append(f"| `{name}` | {need} | {help_text}{choices} |")
    return rows


def _common_flags(subs: dict[str, argparse.ArgumentParser]) -> tuple[set[str], list[str]]:
    """Flags most commands share, documented once instead of on every verb."""
    seen: dict[str, tuple[int, argparse.Action]] = {}
    for sub in subs.values():
        for action in sub._actions:  # noqa: SLF001
            longs = [o for o in action.option_strings if o.startswith("--")]
            if not longs or isinstance(action, argparse._HelpAction):  # noqa: SLF001
                continue
            count, first = seen.get(longs[0], (0, action))
            seen[longs[0]] = (count + 1, first)
    threshold = (len(subs) + 1) // 2
    common = {flag for flag, (count, _a) in seen.items() if count >= threshold}
    rows = [f"| `{flag}` | {COMMON_HELP.get(flag) or _clean(seen[flag][1].help, seen[flag][1])} |" for flag in sorted(common)]
    return common, rows


def render() -> str:
    parser = _parser()
    subs = _subparsers(parser)
    common, common_rows = _common_flags(subs)
    out = [HEADER.rstrip("\n"), ""]
    out += [
        "These are accepted wherever a command lists them in its own usage; they are",
        "documented once here instead of on every command.",
        "",
        "| Flag | What it does |",
        "|---|---|",
        *common_rows,
        "",
        "## Contents",
        "",
    ]
    placed: list[str] = []
    for title, _blurb, verbs in GROUPS:
        present = [v for v in verbs if v in subs]
        if present:
            out.append(f"- **{title}** — " + " · ".join(f"[`{v}`](#fux-{v})" for v in present))
            placed += present
    other = sorted(set(subs) - set(placed))
    if other:
        out.append("- **Other** — " + " · ".join(f"[`{v}`](#fux-{v})" for v in other))
    out.append("")
    sections = [(t, b, [v for v in vs if v in subs]) for t, b, vs in GROUPS]
    if other:
        sections.append(("Other", "Commands not yet placed in a group — the test fails until each is placed.", other))
    for title, blurb, verbs in sections:
        if not verbs:
            continue
        out += [f"## {title}", "", blurb, ""]
        for verb in verbs:
            sub = subs[verb]
            out += [f"### `fux {verb}`", "", _clean(_help_of(parser, verb)).replace("\\|", "|") + ".".rstrip(), ""]
            out += ["```text", _usage(verb, sub), "```", ""]
            examples = EXAMPLES.get(verb, ())
            if examples:
                out += ["**Examples**", "", "```sh", *examples, "```", ""]
            args = _arg_rows(sub)
            if args:
                out += ["| Argument | | What it is |", "|---|---|---|", *args, ""]
            flags = _flag_rows(sub, common)
            if flags:
                out += ["| Flag | What it does |", "|---|---|", *flags, ""]
            elif not args:
                out += ["Takes no arguments and no command-specific flags.", ""]
    text = "\n".join(out).rstrip("\n") + "\n"
    return text.replace("..\n", ".\n").replace(".).", ").")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="generate docs/commands.md from the fux CLI")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    text = render()
    if args.write:
        OUT.write_text(text, encoding="utf-8")
        print(f"{OUT.relative_to(ROOT)}: regenerated")
        return 0
    current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    if current == text:
        return 0
    diff = difflib.unified_diff(current.splitlines(), text.splitlines(), "docs/commands.md", "generated", lineterm="", n=1)
    sys.stdout.write("\n".join(list(diff)[:60]) + "\n")
    print("docs/commands.md is stale: run `python scripts/gen-commands.py --write`")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
