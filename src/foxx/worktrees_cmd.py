"""`foxx worktrees` — the register of this repository's checkouts, read or edited.

**Owned by [SR-WORKTREES](../../records/0167_worktrees.md).** Read-only unless
`add` / `remove` is named; those edit `<git common dir>/foxx/worktrees.toml`, the
one local file, and nothing else.
"""

from __future__ import annotations

import json
import sys

from . import worktrees
from .config import find_root
from .constants import fixed
from .errors import FoxxError


def cmd_worktrees(args) -> int:
    root = find_root()
    if root is None:
        raise FoxxError("not inside a foxx repository (no foxx.toml or .git found up the tree)")
    action = getattr(args, "action", None)
    if action in ("add", "remove"):
        if not args.path:
            raise FoxxError(f"foxx worktrees {action}: give a path")
        text = (
            worktrees.add(root, args.path, as_dir=bool(args.dir))
            if action == "add"
            else worktrees.remove(root, args.path)
        )
        print(text)
        return 0
    rows = worktrees.list_all(root)
    if getattr(args, "json", False):
        print(json.dumps({"config": str(worktrees.config_path(root)), "worktrees": [w.as_dict() for w in rows]}, indent=fixed("json", "indent")))
        return 0
    print(f"register: {worktrees.config_path(root)}", file=sys.stderr)
    for w in rows:
        shown = w.written if w.written == w.real else f"{w.written} -> {w.real}"
        print(f"{w.state:<20} {w.branch or '-':<24} {','.join(w.sources):<10} {shown}")
    return 0
