"""The worktree register — which checkouts of this repository exist on THIS machine.

**Owned by [SR-WORKTREES](../../records/0167_worktrees.md)** (W-307 phase 2,
[SR-LAW-16](../../records/0018_LAW-16-a-checkout-answers-for-itself.md)). Three
sources add up and are de-duplicated by REAL path: git's own list of linked
worktrees (`<common dir>/worktrees/*/gitdir`, read directly), `dirs` — folders
that hold worktrees, each listed one level deep — and `paths`, single worktrees
named one by one. A symlink may be written anywhere; what is compared is the real
path.

The file is `<git common dir>/foxx/worktrees.toml`: **local, never committed**,
and the one place every checkout of the repository reads the same copy of. A
MISSING file means git's own list only (L12 decision 3a); a file that exists with
a key missing is a hard stop.

**The identity rule.** A candidate counts only if it is a checkout of THIS
repository — its `.git` leads to this common dir — or the main checkout itself.
Anything else is `not this repository`, and foxx never reads another repository's
files because a path was typed here.

Nothing here runs a git command: the files git writes are plain text.
"""

from __future__ import annotations

import json
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .constants import fixed
from .errors import FoxxError

__all__ = ["Config", "Worktree", "add", "common_dir", "config_path", "list_all", "load", "remove", "write_default"]

_T = fixed("worktrees", "table")


@dataclass(frozen=True)
class Config:
    discover: bool
    dirs: tuple[str, ...]
    paths: tuple[str, ...]
    present: bool = False


@dataclass(frozen=True)
class Worktree:
    written: str
    real: str
    branch: "str | None"
    sources: tuple[str, ...]
    state: str

    def as_dict(self) -> dict:
        return {"path": self.written, "real_path": self.real, "branch": self.branch,
                "sources": list(self.sources), "state": self.state}


def _git_dirs(root: Path) -> "tuple[Path, Path] | None":
    """`(gitdir, common dir)` of the checkout at `root`, or `None` — no git command."""
    dot = root / fixed("checkouts", "git_entry")
    if dot.is_dir():
        return dot, dot
    if not dot.is_file():
        return None
    text = dot.read_text(encoding="utf-8").strip()
    if not text.startswith("gitdir:"):
        return None
    gitdir = Path(text.split(":", 1)[1].strip())
    if not gitdir.is_absolute():
        gitdir = (root / gitdir).resolve()
    pointer = gitdir / fixed("checkouts", "commondir_file")
    common = (gitdir / pointer.read_text(encoding="utf-8").strip()).resolve() if pointer.is_file() else gitdir
    return gitdir, common


def common_dir(root: Path) -> Path:
    found = _git_dirs(root)
    if found is None:
        raise FoxxError(fixed(_T, "not_git").format(root=root))
    return found[1]


def config_path(root: Path) -> Path:
    return common_dir(root) / fixed(_T, "dir") / fixed(_T, "file")


def _strings(value, key: str, path: Path) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise FoxxError(fixed(_T, "bad_type").format(path=path, key=key, want="a list of strings"))
    return tuple(value)


def load(root: Path) -> Config:
    """The register's file — defaults when it is absent, a hard stop when it is wrong."""
    path = config_path(root)
    if not path.is_file():
        return Config(bool(fixed(_T, "default_discover")), (), (), present=False)
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise FoxxError(fixed(_T, "bad_toml").format(path=path, error=exc)) from exc
    body = data.get(fixed(_T, "table"))
    if not isinstance(body, dict):
        raise FoxxError(fixed(_T, "bad_table").format(path=path))
    keys = list(fixed(_T, "keys"))
    for key in body:
        if key not in keys:
            raise FoxxError(fixed(_T, "unknown_key").format(path=path, key=key, keys=", ".join(keys)))
    for key in keys:
        if key not in body:
            raise FoxxError(fixed(_T, "missing_key").format(path=path, key=key))
    discover = body["discover"]
    if not isinstance(discover, bool):
        raise FoxxError(fixed(_T, "bad_type").format(path=path, key="discover", want="true or false"))
    return Config(discover, _strings(body["dirs"], "dirs", path), _strings(body["paths"], "paths", path), True)


def _render(config: Config) -> str:
    def items(values):
        return "[" + ", ".join(json.dumps(v) for v in values) + "]"

    return (
        f"[{fixed(_T, 'table')}]\n"
        f"discover = {'true' if config.discover else 'false'}\n"
        f"dirs = {items(config.dirs)}\n"
        f"paths = {items(config.paths)}\n"
    )


def _write(root: Path, config: Config) -> Path:
    path = config_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_render(config), encoding="utf-8")
    return path


def write_default(root: Path) -> "Path | None":
    """`foxx doctor --fix`: write the file, every key, when there is none. `None` if present."""
    if config_path(root).is_file():
        return None
    return _write(root, Config(bool(fixed(_T, "default_discover")), (), ()))


def add(root: Path, entry: str, *, as_dir: bool) -> str:
    config = load(root)
    kind = "dirs" if as_dir else "paths"
    current = list(config.dirs if as_dir else config.paths)
    if entry in current:
        return fixed(_T, "present").format(entry=entry)
    current.append(entry)
    new = Config(config.discover, tuple(current) if as_dir else config.dirs, config.paths if as_dir else tuple(current))
    _write(root, new)
    return fixed(_T, "added").format(kind=kind, entry=entry)


def remove(root: Path, entry: str) -> str:
    config = load(root)
    real = os.path.realpath(os.path.expanduser(entry))
    hit = lambda e: e == entry or os.path.realpath(os.path.expanduser(e)) == real  # noqa: E731
    dirs = tuple(e for e in config.dirs if not hit(e))
    paths = tuple(e for e in config.paths if not hit(e))
    if dirs == config.dirs and paths == config.paths:
        return fixed(_T, "absent").format(entry=entry)
    _write(root, Config(config.discover, dirs, paths))
    return fixed(_T, "removed").format(entry=entry)


def _identity(real: Path, common: Path) -> "tuple[str, str | None]":
    """`(state, branch)` of the candidate at `real` against this repository's `common` dir."""
    if not real.exists():
        return fixed(_T, "state_missing"), None
    found = _git_dirs(real)
    if found is None or found[1].resolve() != common.resolve():
        return fixed(_T, "state_foreign"), None
    head = found[0] / fixed(_T, "head_file")
    text = head.read_text(encoding="utf-8").strip() if head.is_file() else ""
    prefix = fixed(_T, "head_ref_prefix")
    return fixed(_T, "state_ok"), (text[len(prefix):] if text.startswith(prefix) else fixed(_T, "detached"))


def _expand(entry: str, main: Path) -> Path:
    path = Path(os.path.expanduser(entry))
    return path if path.is_absolute() else main / path


def list_all(root: Path) -> list[Worktree]:
    """Every checkout foxx knows of: git's list ∪ `dirs` ∪ `paths`, one row per REAL path."""
    common = common_dir(root)
    config = load(root)
    main = common.parent if common.name == fixed("checkouts", "git_entry") else root
    seen: dict[str, tuple[str, list[str]]] = {}

    def note(written: str, path: Path, source: str) -> None:
        real = os.path.realpath(path)
        if real in seen:
            if source not in seen[real][1]:
                seen[real][1].append(source)
        else:
            seen[real] = (written, [source])

    gits, dirs, paths = fixed(_T, "sources")
    if config.discover:
        note(str(main), main, gits)
        listed = common / fixed(_T, "linked_dir")
        if listed.is_dir():
            for entry in sorted(listed.iterdir()):
                pointer = entry / fixed(_T, "gitdir_file")
                if pointer.is_file():
                    where = Path(pointer.read_text(encoding="utf-8").strip()).parent
                    note(str(where), where, gits)
    for folder in config.dirs:
        base = _expand(folder, main)
        if not base.is_dir():
            note(folder, base, dirs)
            continue
        for child in sorted(base.resolve().iterdir()):
            if child.is_dir() and os.path.lexists(child / fixed("checkouts", "git_entry")):
                note(str(base / child.name), child, dirs)
    for entry in config.paths:
        note(entry, _expand(entry, main), paths)

    rows = []
    for real, (written, sources) in seen.items():
        state, branch = _identity(Path(real), common)
        rows.append(Worktree(written, real, branch, tuple(sources), state))
    return sorted(rows, key=lambda w: (w.real))
