import io
import json

import numpy as np
import pytest

from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.vectors import VectorIndex, chunk_text


def letters(text):
    t = text.lower()
    return [float(t.count(c)) for c in "abcdefghijklmnopqrstuvwxyz"]


class Fake:
    def __init__(self):
        self.calls = []

    def __call__(self, texts):
        self.calls.append(list(texts))
        return [letters(t) for t in texts]


def mk(id, text, headings=()):
    return Chunk(id, id.split("#")[0], "T", tuple(headings), text)


def test_chunk_text():
    assert chunk_text(mk("a#0", "body", ("H1", "H2"))) == "H1 > H2\nbody"
    assert chunk_text(mk("a#0", "body")) == "body"


def test_search_ranks_closest_and_breaks_ties_by_id():
    chunks = [mk("b#0", "zzzz"), mk("a#0", "aaaa"), mk("c#0", "aaaa")]
    res = VectorIndex(chunks, Fake()).search("aaa")
    assert [r.chunk.id for r in res] == ["a#0", "c#0", "b#0"]


def test_vectors_are_normalised_and_zero_vector_is_safe():
    idx = VectorIndex([mk("a#0", "hello world")], Fake())
    score = idx.search("hello world")[0].score
    assert abs(score - 1.0) < 1e-6
    zero = VectorIndex([mk("a#0", "!!!"), mk("b#0", "abc")], Fake())
    res = {r.chunk.id: r.score for r in zero.search("abc")}
    assert res["a#0"] == 0.0
    assert zero.search("!!!")[0].score == 0.0


def test_limit_empty_index_and_empty_query():
    idx = VectorIndex([mk("a#0", "aa"), mk("b#0", "bb"), mk("c#0", "cc")], Fake())
    assert len(idx.search("a", limit=2)) == 2
    assert idx.search("a", limit=0) == []
    assert idx.search("", limit=5) == []
    assert VectorIndex([], Fake()).search("a") == []


def test_embedding_runs_in_batches():
    fake = Fake()
    VectorIndex([mk(f"d#{i}", "x") for i in range(5)], fake, batch_size=2)
    assert [len(c) for c in fake.calls] == [2, 2, 1]


def test_save_load_roundtrip_without_embedding(tmp_path):
    chunks = [mk("a#0", "aaa"), mk("b#0", "bbb"), mk("c#0", "abc")]
    idx = VectorIndex(chunks, Fake())
    path = tmp_path / "sub" / "v.npz"
    idx.save(path)
    fake = Fake()
    loaded = VectorIndex.load(path, chunks, fake)
    assert fake.calls == []
    assert [(r.chunk.id, r.score) for r in loaded.search("ab")] == [
        (r.chunk.id, r.score) for r in idx.search("ab")
    ]
    with pytest.raises(ValueError):
        VectorIndex.load(path, chunks[:2], Fake())


def make_dirs(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.md").write_text("# Hints\n\nUse a type hint here.\n", encoding="utf-8")
    (corpus / "b.md").write_text("# Other\n\nnothing at all\n", encoding="utf-8")
    ev = tmp_path / "eval"
    ev.mkdir()
    (ev / "questions.json").write_text(
        json.dumps([{"id": "m1", "question": "type hint", "files": ["a.md"]}]), encoding="utf-8"
    )
    (ev / "holdout.json").write_text("[]", encoding="utf-8")
    return corpus, ev


def test_cli_vector_creates_cache_and_reuses_it(tmp_path):
    corpus, ev = make_dirs(tmp_path)
    cache = tmp_path / "c" / "v.npz"
    argv = ["eval-retrieval", "--retriever", "vector", "--corpus", str(corpus),
            "--eval", str(ev), "--cache", str(cache)]
    fake = Fake()
    buf = io.StringIO()
    assert main(argv, out=buf, embedder=fake) == 0
    assert "Recall@5:" in buf.getvalue()
    assert cache.exists()
    first = len(fake.calls)
    assert first > 0
    assert main(argv, out=io.StringIO(), embedder=fake) == 0
    # second run embeds only the questions (one call each), not the fragments
    assert all(len(c) == 1 for c in fake.calls[first:])


def test_cli_bm25_still_works_and_unknown_retriever_is_usage(tmp_path, capsys):
    corpus, ev = make_dirs(tmp_path)
    base = ["--corpus", str(corpus), "--eval", str(ev)]
    buf = io.StringIO()
    assert main(["eval-retrieval", "--retriever", "bm25", *base], out=buf) == 0
    assert "Recall@5: 1.000" in buf.getvalue()
    assert main(["eval-retrieval", "--retriever", "nope", *base], out=io.StringIO()) == 2
    assert "usage: python -m docsearch eval-retrieval" in capsys.readouterr().err


def test_no_fastembed_imported():
    import sys

    assert "fastembed" not in sys.modules
    assert isinstance(np.zeros(1), np.ndarray)
