"""A URL whose first fetch never became a record is fetched again.

W-258's live capture, 2026-12-19: a corpus first listed with a decoder that does
not exist (`decoder=markdown`) fetched every URL and stored each validator
token, but indexed nothing. After the line was fixed, every later ingest asked
`validate()` first, heard "unchanged", and carried forward a record that did not
exist. The documents never arrived, not even under `--refetch-all`.

`validate()`'s "unchanged" means "keep the record you have". It may only be
asked about a URL that HAS one.
"""

from __future__ import annotations

from l12_fixtures import config_file, write_config, write_dirs, write_urls

from foxx import store
from foxx.ingest.run import run

FETCHER = (
    'def fetch(url):\n    return ("# Page\\n\\nbody words here\\n".encode(), "text/markdown")\n'
    'def validate(url):\n    return "etag-v1"\n'
)


def _repo(root, decoder):
    root.mkdir(parents=True, exist_ok=True)
    (root / "foxx.toml").write_text(
        '[sources]\n[sources.url]\n[sources.url.routes]\n"x.test" = "mw"\n', encoding="utf-8"
    )
    fetchers = root / ".foxx" / "fetchers"
    fetchers.mkdir(parents=True)
    (fetchers / "mw.py").write_text(FETCHER, encoding="utf-8")
    (root / ".foxx" / "sources").mkdir(parents=True)
    write_urls(root, f"https://x.test/doc fetch=mw decoder={decoder}\n")
    write_dirs(root, "docs\n")
    config_file(root, "pii").write_text("", encoding="utf-8")
    write_config(root)
    (root / "docs").mkdir()
    (root / "docs" / "a.md").write_text("# Doc A\n\nrepo body\n", encoding="utf-8")
    return root


def test_a_url_that_failed_its_first_decode_is_indexed_once_the_line_is_fixed(tmp_path):
    root = _repo(tmp_path, decoder="markdown")  # not a decoder
    run(root, refresh_urls=True, full=False)
    assert "url:https://x.test/doc" not in store.read_index(root)

    write_urls(root, "https://x.test/doc fetch=mw decoder=prose\n")
    report = run(root, refresh_urls=True, full=False)
    assert "url:https://x.test/doc" in store.read_index(root)
    assert report.validated == 0, "no record existed, so validate() had nothing to keep"


def test_a_url_with_a_record_is_still_skipped_by_an_unchanged_token(tmp_path):
    """The saving is kept where it is correct: a URL that HAS a record."""
    root = _repo(tmp_path, decoder="prose")
    run(root, refresh_urls=True, full=False)
    assert "url:https://x.test/doc" in store.read_index(root)
    report = run(root, refresh_urls=True, full=False)
    assert report.validated == 1
    assert "url:https://x.test/doc" in store.read_index(root)
