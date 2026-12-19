"""A query against an index with no documents answers "nothing", never crashes.

W-258's live capture, 2026-12-19: `foxx setup`, an ingest that indexed nothing,
then `ask`, `find` or `answer` raised `ZeroDivisionError` in
`Corpus.avg_wlen`. The Node reader already returned 0.0 there
(`node/src/query/rank.mjs`).
"""

from __future__ import annotations

from foxx.query.rank import Corpus


def test_avg_wlen_of_an_empty_corpus_is_zero_like_the_node_twin():
    assert Corpus(n=0, total_wlen=0.0).avg_wlen == 0.0


def test_avg_wlen_is_unchanged_for_a_corpus_with_documents():
    assert Corpus(n=4, total_wlen=10.0).avg_wlen == 2.5
