"""W-306 / SR-LAW-15 as a user meets it — the real CLI, a real git repository.

`foxx add --off` writes the rule, and from the next question on the document is
never shown: not by `ask`, `find`, `answer`, `register`, nor `inspect`. It stays
indexed (`foxx ingest` still holds it), and `foxx doctor` says how many are off.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from l12_fixtures import config_file, write_config, write_dirs


def _foxx(root: Path, *argv: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "foxx.cli", *argv],
        capture_output=True, text=True, encoding="utf-8", cwd=root,
    )


def _repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "me@corp.com"], cwd=tmp_path, check=True)
    (tmp_path / "foxx.toml").write_text("[sources]\n", encoding="utf-8")
    write_dirs(tmp_path, "docs\n")
    config_file(tmp_path, "pii").write_text("", encoding="utf-8")
    write_config(tmp_path)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "rota.md").write_text("# Rota\n\nthe rota hands over Monday\n", encoding="utf-8")
    (tmp_path / "docs" / "salary.md").write_text("# Salary bands\n\nthe rota of salary bands, Monday\n", encoding="utf-8")
    ingest = _foxx(tmp_path, "ingest", "--no-accelerator", "--no-progress")
    assert ingest.returncode == 0, ingest.stderr
    return tmp_path


def _locs(out: str) -> list[str]:
    return [r["loc"] for r in json.loads(out)["results"]]


def test_a_document_turned_off_is_never_shown_and_is_still_indexed(tmp_path):
    root = _repo(tmp_path)
    assert "docs/salary.md" in _locs(_foxx(root, "ask", "rota monday", "--json").stdout)

    added = _foxx(root, "add", "docs/salary.md", "--off")
    assert added.returncode == 0, added.stderr
    assert "off:" in (root / ".foxx" / "sources.yaml").read_text(encoding="utf-8")

    for argv in (("ask", "rota monday", "--json"), ("ask", "rota monday", "--json", "--scan"), ("find", "salary", "--json")):
        out = _foxx(root, *argv)
        assert out.returncode == 0, out.stderr
        assert "docs/salary.md" not in out.stdout, argv

    assert "docs/salary.md" not in _foxx(root, "register").stdout
    assert "docs/salary.md" not in _foxx(root, "register", "--json").stdout
    assert "docs/salary.md" not in _foxx(root, "inspect", "--json", "--no-progress").stdout

    # Still indexed: the committed register that ingest writes keeps the row.
    assert "docs/salary.md" in (root / ".foxx" / "index" / "REGISTER").read_text(encoding="utf-8")
    assert "documents off" in _foxx(root, "doctor").stdout


def test_off_for_follows_the_askers_git_email(tmp_path):
    root = _repo(tmp_path)
    assert _foxx(root, "add", "docs/salary.md", "--off-for", "*@corp.com").returncode == 0
    assert "docs/salary.md" not in _foxx(root, "ask", "rota monday", "--json").stdout
    subprocess.run(["git", "config", "user.email", "x@elsewhere.org"], cwd=root, check=True)
    assert "docs/salary.md" in _foxx(root, "ask", "rota monday", "--json").stdout
