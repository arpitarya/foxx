"""Documents turned off — who is asking, and which documents that hides.

**Owned by [SR-LAW-15](../../records/0017_LAW-15-off-means-off.md)**
(W-306, Arpit 2026-12-16). A document listed under `off:` in
`.foxx/sources.yaml` stays in the index — its terms, its statistics, its edges —
and is never shown. This module is the part that turns the file's rules into
*the set of documents off for this asker*; `query/rank.py::Weighting` carries
that set to the one scorer both candidate paths reach.

## The condition is the asker's git email

`for:` rules are off when the email matches a pattern, `unless:` rules when it
matches none, a plain rule always. **No git email fails closed** (ruled
2026-12-16): `for` rules do not match, `unless` rules do.

**The email is read with ONE `git config --list --show-origin` call and held in
memory only** — never on disk, because a disk cache is the one that goes stale
and shows the wrong person's view. A command run reads it once. A server
(`foxx serve` / `mcp` / `lsp`) calls `asker_email` for every question; the call
re-stats the config files the value came from and re-reads only when one of
them moved, appeared or went — and always re-reads while a `GIT_CONFIG*`
variable is set. ⚠ **Hidden, not locked**: anyone can change their git email, and
nothing here is access control.

A repository with no `off:` rule never reaches git: `for_root` returns
`EMPTY` before it looks for an email (gate G0).
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .acquire.sourcesfile import MODE_ALL, MODE_FOR, MODE_UNLESS, OffRule
from .constants import fixed, table

__all__ = ["EMPTY", "Resolved", "asker_email", "for_repo", "for_root", "forget", "loc_of_id", "matches", "prune", "resolve"]

_GIT = list(fixed("off", "git_argv"))
_KEY = fixed("off", "email_key")
_ENV = fixed("off", "env_prefix")
_EXTRA = tuple(fixed("off", "extra_files"))
_TIMEOUT = fixed("off", "timeout_s")
_ORIGIN = fixed("off", "origin_file")
_TEXTS = table("off_messages")


@dataclass(frozen=True)
class Resolved:
    """What is off for one asker: the email read, the rules that took effect."""

    email: "str | None" = None
    #: Repository paths and directories off for this asker (a directory covers
    #: everything under it, at a `/` boundary — `is_archived_loc`'s rule).
    paths: frozenset[str] = frozenset()
    #: URLs off for this asker — exact, never a prefix.
    urls: frozenset[str] = frozenset()
    #: Every rule that took effect, `(value, mode, patterns)`, sorted — what
    #: `--why`, `foxx doctor` and the receipt print.
    matched: tuple[tuple[str, str, tuple[str, ...]], ...] = field(default=())

    def __bool__(self) -> bool:
        return bool(self.paths or self.urls)

    def rules_json(self) -> list:
        """`matched` as JSON-safe lists — what the receipt and `--why` print."""
        return [[value, mode, list(patterns)] for value, mode, patterns in self.matched]

    def is_off(self, loc: str) -> bool:
        """`loc` is off for this asker. Exact for a URL, `/`-bounded for a path."""
        if loc in self.urls or loc in self.paths:
            return True
        if not self.paths:
            return False
        at = loc.rfind("/")
        while at > 0:
            loc = loc[:at]
            if loc in self.paths:
                return True
            at = loc.rfind("/")
        return False


EMPTY = Resolved()


# -- the asker ---------------------------------------------------------------

#: root -> (email or None, fingerprint). Memory only (SR-LAW-15 decision 8).
_CACHE: dict[str, "tuple[str | None, tuple]"] = {}


def forget() -> None:
    """Drop what is held — a test's reset; a server never needs it."""
    _CACHE.clear()


def _stat(path: str) -> "tuple[int, int] | None":
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_size, st.st_mtime_ns)


def _read_git(root: Path) -> "tuple[str | None, tuple]":
    """`(email, fingerprint)` from one `git config --list --show-origin` call."""
    argv = [part.format(root=str(root)) for part in _GIT]
    try:
        out = subprocess.run(
            argv, capture_output=True, text=True, timeout=_TIMEOUT, check=False,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None, ()
    email: "str | None" = None
    files: list[str] = []
    for line in out.splitlines():
        origin, _, rest = line.partition("\t")
        if origin.startswith(_ORIGIN):
            name = origin[len(_ORIGIN):]
            # git prints the repository's own config relative to where it ran.
            name = name if os.path.isabs(name) else os.path.join(str(root), name)
            if name not in files:
                files.append(name)
        key, _, value = rest.partition("=")
        if key.lower() == _KEY:
            email = value.strip().lower() or None  # git's own rule: the last one wins
    watch = sorted({*files, *(os.path.expanduser(p) for p in _EXTRA)})
    return email, tuple((path, _stat(path)) for path in watch)


def _fresh(fingerprint: tuple) -> bool:
    return all(_stat(path) == stat for path, stat in fingerprint)


def asker_email(root: Path) -> "str | None":
    """The asker's git `user.email`, trimmed and lower-cased; `None` when there is none.

    Held in memory for this process. Re-validated on every call by `stat` alone,
    so a long-running server notices a changed config file on its next question;
    never cached while a `GIT_CONFIG*` variable is set.
    """
    key = str(root)
    held = _CACHE.get(key)
    volatile = any(name.startswith(_ENV) for name in os.environ)
    if held is not None and not volatile and _fresh(held[1]):
        return held[0]
    email, fingerprint = _read_git(root)
    _CACHE[key] = (email, fingerprint)
    return email


# -- the rules ---------------------------------------------------------------


@lru_cache(maxsize=256)
def _glob(pattern: str) -> "re.Pattern[str]":
    return re.compile(
        "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in pattern),
        re.IGNORECASE | re.DOTALL,
    )


def matches(email: "str | None", patterns: tuple[str, ...]) -> bool:
    """Whole-string glob (`*`, `?`), case-insensitive. No email matches nothing."""
    return email is not None and any(_glob(p).fullmatch(email) for p in patterns)


def _is_off(rule: OffRule, email: "str | None") -> bool:
    if rule.mode == MODE_ALL:
        return True
    if rule.mode == MODE_FOR:
        return matches(email, rule.patterns)
    return not matches(email, rule.patterns)  # MODE_UNLESS — and no email is "does not match"


def resolve(rules, email: "str | None") -> Resolved:
    """The set of documents off for `email` under `rules` — a pure function."""
    paths: set[str] = set()
    urls: set[str] = set()
    took: list[tuple[str, str, tuple[str, ...]]] = []
    for rule in rules:
        if not _is_off(rule, email):
            continue
        (urls if rule.url else paths).add(rule.value)
        took.append((rule.value, rule.mode, rule.patterns))
    if not took:
        return Resolved(email=email)
    return Resolved(email, frozenset(paths), frozenset(urls), tuple(sorted(took)))


def for_root(root: Path, rules) -> Resolved:
    """`rules` resolved for whoever is asking from `root`.

    **Reads no email when no rule needs one** — a repository with no `off:` list
    never runs git (G0), and one with only plain rules does not either.
    """
    rules = tuple(rules)
    if not rules:
        return EMPTY
    needs = any(r.mode != MODE_ALL for r in rules)
    return resolve(rules, asker_email(root) if needs else None)


def for_repo(root: Path) -> Resolved:
    """What is off for whoever asks from `root`, read from its `.foxx/sources.yaml`.

    The one entry point every surface calls (SR-LAW-15 decision 3: *off
    everywhere*). **Tolerant exactly as `_archived_ranking` is** — no `foxx.toml`,
    no sources file or one that does not parse is "nothing off", never a failed
    question — and `EMPTY` before any email is read when no rule exists.
    """
    from .acquire.sourcesfile import read
    from .config import CONFIG_NAME, load as load_config
    from .errors import FoxxError

    if not (root / CONFIG_NAME).is_file():
        return EMPTY
    try:
        return for_root(root, read(root, load_config(root).sources_file).off)
    except FoxxError:
        return EMPTY


def loc_of_id(doc_id: str) -> str:
    """A document id's location: `file:docs/a.md` -> `docs/a.md`; a `url:` id is its URL."""
    for prefix in ("file:", "url:"):
        if doc_id.startswith(prefix):
            return doc_id[len(prefix):]
    return doc_id


_GONE = object()


def prune(hidden: Resolved, payload):
    """`payload` with every document turned off removed — for a surface that
    builds a report over the whole index (the explorer's Documents and Index tabs).

    A dict naming an off document by `loc` or `id`, and a bare string that is one,
    drop out of their list; the rest is left alone. **A count the report states
    about itself is not recomputed** — the explorer is a diagnostic, and this
    keeps a hidden document's name and text out of it, which is the promise.
    """
    if not hidden:
        return payload

    def walk(node):
        if isinstance(node, dict):
            for key in ("loc", "id"):
                val = node.get(key)
                if isinstance(val, str) and hidden.is_off(loc_of_id(val)):
                    return _GONE
            kept = {k: v for k, v in ((k, walk(v)) for k, v in node.items()) if v is not _GONE}
            # A wrapper whose only content was an off document goes with it.
            return kept if kept or not node else _GONE
        if isinstance(node, list):
            return [v for v in (walk(x) for x in node) if v is not _GONE]
        if isinstance(node, str) and hidden.is_off(loc_of_id(node)) and node != "":
            return _GONE
        return node

    out = walk(payload)
    return {} if out is _GONE else out
