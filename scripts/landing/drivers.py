"""Installing the structural merge drivers — SR-ARCHITECTURE decision 10.

Each driver is registered in the repository's `.git/config` as
`merge.landing-<driver>`, and `.gitattributes` gets one line per
`landing.toml` `[merge]` path, inside a block landing owns. Usable from
plain git: `git merge` and `git cherry-pick` call the drivers too.
"""
import shlex
import sys
from pathlib import Path

from landing import git
from landing.merge import DRIVERS

BEGIN = "# landing:begin — written by `scripts/land drivers` from landing.toml [merge]; edit that, not this"
END = "# landing:end"
MARKS = (("# landing:begin", END), ("# lockmaster:begin", "# lockmaster:end"))   # the new block, the old one


def driver_command(name):
    script = Path(__file__).with_name("merge.py").resolve()
    return "{} {} {} %O %A %B %P".format(shlex.quote(sys.executable), shlex.quote(str(script)), name)


def attributes_block(merge):
    lines = [BEGIN]
    for path, driver in merge.items():
        if any(c.isspace() for c in path):
            raise ValueError("a [merge] path with whitespace cannot go into .gitattributes: " + path)
        lines.append("{} merge=landing-{}".format(path, driver))
    return lines + [END]


def write_attributes(root, merge):
    """Replace landing's block in `.gitattributes` (or add it); everything
    else in the file is kept as it is. Returns True when the file changed."""
    path = Path(root) / ".gitattributes"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    lines = old.splitlines()
    for begin, end_mark in MARKS:
        if begin in "\n".join(lines):
            start = next(i for i, l in enumerate(lines) if l.startswith(begin))
            end = next((i for i in range(start, len(lines)) if lines[i] == end_mark), len(lines) - 1)
            lines = lines[:start] + lines[end + 1:]
    while lines and not lines[-1].strip():
        lines.pop()
    block = attributes_block(merge) if merge else []
    new_lines = lines + ([""] if lines and block else []) + block
    new = "\n".join(new_lines) + ("\n" if new_lines else "")
    if new == old:
        return False
    if new:
        path.write_text(new, encoding="utf-8")
    elif path.exists():
        path.write_text("", encoding="utf-8")
    return True


def stale(repo):
    """The drivers whose registered command cannot run on this machine — its
    interpreter or merge.py is missing here, as when `install` ran on another
    surface (the Cowork bridge sees the repository at another path). Only
    drivers that are registered count; an unregistered one is `doctor`'s."""
    out = []
    for name in DRIVERS:
        code, cmd, _ = git.run(["config", "--get", "merge.landing-{}.driver".format(name)], repo.root,
                               check=False)
        if code != 0:
            continue
        try:
            words = shlex.split(cmd.strip())
        except ValueError:
            words = []
        if len(words) < 2 or not Path(words[0]).exists() or not Path(words[1]).exists():
            out.append(name)
    return out


def heal(repo):
    """Re-register the drivers when their command points at another machine's
    paths (SR-ARCHITECTURE decision 10). Returns the drivers re-pointed."""
    names = stale(repo)
    for name in names:
        git.run(["config", "merge.landing-{}.driver".format(name), driver_command(name)], repo.root)
    return names


def install(repo):
    """Register every driver in .git/config; write .gitattributes from [merge]."""
    for name in DRIVERS:
        key = "merge.landing-" + name
        git.run(["config", key + ".name", "scripts/land " + name + " (SR-ARCHITECTURE decision 10)"], repo.root)
        git.run(["config", key + ".driver", driver_command(name)], repo.root)
    changed = write_attributes(repo.root, repo.config.merge)
    return changed
