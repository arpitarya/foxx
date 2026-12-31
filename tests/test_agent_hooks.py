"""The work-system hooks SR-LAW-14, SR-WORK-NOW, SR-WORK-CLEANUP, SR-WORK-BLOCKERS
and SR-WORK-SESSION own, and the landing engine they drive (SR-WORK-SESSION
decision 15, W-312).

They were lockmaster's kit until 2026-12-31; they are this repository's own code
now, and the engine is `scripts/landing/`, run by `scripts/land`. Their behaviour
— landing, claims, the queue, the NOW ledger's one row per live session,
worktree cleanup never losing a file — is tested in `scripts/landing-tests/`
(`python3 -m unittest discover -s scripts/landing-tests`). What this file shows:

- the landing engine is here: `scripts/land`, `scripts/landing/` and
  `landing.toml`, and no lockmaster pin is left;
- every work-system hook is on disk and registered exactly once — no second
  entry under another command spelling;
- this repo's `work/MACHINE.md` and `work/NOW.md` are in the shape the hooks read.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ROOT / ".claude" / "settings.json"
HOOKS = ROOT / ".claude" / "hooks"

_PY = 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/{}"'
_SH = "$CLAUDE_PROJECT_DIR/.claude/hooks/{}"
WORK_SYSTEM = {
    _SH.format("guard-open-work-inbox.sh"), _SH.format("inject-inbox.sh"),
    _SH.format("release-locks.sh"), _SH.format("require-progress.sh"),
    _SH.format("session-lock.sh"), _SH.format("stop-if-blocked.sh"),
    *(_PY.format("auto-land.py") + " " + a for a in ("edit", "end", "start", "stop")),
    _PY.format("block-main.py"), _PY.format("claim-guard.py"),
    *(_PY.format("disk-budget.py") + " " + a for a in ("post", "pre", "prompt")),
    *(_PY.format("now-ledger.py") + " " + a for a in ("end", "show", "start", "stop", "sync")),
    *(_PY.format("work-files.py") + " " + a for a in ("edit", "stop")),
}


def _hook_file(command: str) -> str:
    return re.search(r"\.claude/hooks/([^\" ]+)", command).group(1)


def test_the_landing_engine_is_this_repositorys_own():
    assert (ROOT / "scripts" / "landing" / "land.py").is_file(), "scripts/landing/ is missing"
    land = ROOT / "scripts" / "land"
    assert land.is_file() and os.access(land, os.X_OK), "scripts/land is missing or not executable"
    assert (ROOT / "landing.toml").is_file(), "landing.toml is missing"
    assert not (ROOT / ".claude" / "lockmaster.lock").exists(), "a lockmaster pin came back"
    assert not (ROOT / "lockmaster.toml").exists(), "lockmaster.toml came back; the engine reads landing.toml"


def test_every_work_system_hook_is_registered_exactly_once():
    pairs = [(event, h["command"]) for event, groups in json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"].items()
             for g in groups for h in g["hooks"]]
    commands = [c for _, c in pairs]
    for c in WORK_SYSTEM:
        assert (HOOKS / _hook_file(c)).is_file(), f"{_hook_file(c)} is registered but missing"
    counts = Counter(p for p in pairs if p[1] in WORK_SYSTEM)  # once per event: release-locks runs at Stop and at SessionEnd
    assert {c for _, c in counts} == WORK_SYSTEM, f"hooks not registered: {sorted(WORK_SYSTEM - {c for _, c in counts})}"
    assert all(n == 1 for n in counts.values()), {p: n for p, n in counts.items() if n > 1}
    names = {_hook_file(c) for c in WORK_SYSTEM}
    stray = [c for c in commands if c not in WORK_SYSTEM
             and (m := re.search(r"\.claude/hooks/([^\" ]+)", c)) and m.group(1) in names]
    assert not stray, f"a hook registered under another spelling runs twice: {stray}"


def test_the_budget_row_is_one_the_hook_reads():
    spec = importlib.util.spec_from_file_location("disk_budget", HOOKS / "disk-budget.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.MACHINE == ROOT / "work" / "MACHINE.md"
    assert re.search(r"^\|\s*budget\s*\|\s*[\d.]+\s*GB", mod.MACHINE.read_text(encoding="utf-8"), re.M), (
        "work/MACHINE.md has no `| budget | N GB … |` row; the hook falls back to 5 GB silently"
    )


def test_now_md_has_the_two_tables_the_ledger_writes():
    text = (ROOT / "work" / "NOW.md").read_text(encoding="utf-8")
    assert "## In flight" in text and "| session | surface | started | working on |" in text
    assert "## Resources this session created" in text
    assert "| kind | where | host | session | created |" in text

