"""`foxx serve` and a document turned off (W-306 / SR-LAW-15 decision 3).

The explorer answers an off document as one that is not in the index: not in the
document list, 404 on its X-ray and its probes, and absent from every report.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import urllib.error
import urllib.request

import pytest
from l12_fixtures import config_file, sources_path, write_config, write_dirs

from foxx.serve import HOST, make_server


@pytest.fixture
def server(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True, capture_output=True)
    (tmp_path / "foxx.toml").write_text("[sources]\n", encoding="utf-8")
    write_dirs(tmp_path, "docs\n")
    config_file(tmp_path, "pii").write_text("", encoding="utf-8")
    write_config(tmp_path)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "open.md").write_text("# Open\n\nthe rota hands over Monday\n", encoding="utf-8")
    (tmp_path / "docs" / "secret.md").write_text("# Secret\n\nthe rota of salary bands\n", encoding="utf-8")
    subprocess.run([sys.executable, "-m", "foxx.cli", "ingest"], cwd=tmp_path, capture_output=True, text=True, check=True)
    path = sources_path(tmp_path)
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n  off:\n    - docs/secret.md\n", encoding="utf-8")
    srv = make_server(port=0, root=tmp_path)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://{HOST}:{srv.server_address[1]}"
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=5)


def _get(base: str, path: str):
    try:
        with urllib.request.urlopen(base + path, timeout=60) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


def test_the_document_list_leaves_an_off_document_out_and_counts_the_rest(server):
    status, body = _get(server, "/inspect/documents")
    payload = json.loads(body)
    assert status == 200
    assert [d["loc"] for d in payload["documents"]] == ["docs/open.md"]
    assert payload["count"] == 1


@pytest.mark.parametrize("route", ["/inspect/document?loc=docs/secret.md", "/inspect/document/probes?loc=docs/secret.md"])
def test_an_off_document_has_no_xray_and_no_probes(server, route):
    status, body = _get(server, route)
    assert status == 404
    assert "no indexed document" in body


def test_an_open_document_still_has_its_xray(server):
    status, _ = _get(server, "/inspect/document?loc=docs/open.md")
    assert status == 200
