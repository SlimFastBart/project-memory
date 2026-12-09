import pytest

from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.evalset import Question
from docsearch.metrics import evaluate_retrieval

PAGED = Question("p1", "q", ("u/a.pdf",), (24,))


def _search(*headings, path="u/a.pdf"):
    results = [Result(Chunk(f"{path}#{i}", path, "a", h, "text"), 1.0) for i, h in enumerate(headings)]
    return lambda query, limit: results[:limit]


def test_hit_needs_the_gold_page():
    hit = evaluate_retrieval([PAGED], _search(("a", "Page 24")))
    assert (hit.recall_at_5, hit.mrr, hit.misses) == (1.0, 1.0, [])
    for headings in (("a", "Page 25"), ("a",)):
        miss = evaluate_retrieval([PAGED], _search(headings))
        assert (miss.recall_at_5, miss.mrr, miss.misses) == (0.0, 0.0, ["p1"])


def test_reciprocal_rank_counts_from_the_gold_page():
    report = evaluate_retrieval([PAGED], _search(("a", "Page 1"), ("a", "Page 2"), ("a", "Page 24")))
    assert report.mrr == pytest.approx(1 / 3)


def test_question_without_pages_matches_the_file_only():
    question = Question("m1", "q", ("a.md",))
    for headings in ((), ("a",), ("a", "Page 7")):
        assert evaluate_retrieval([question], _search(headings, path="a.md")).recall_at_5 == 1.0
