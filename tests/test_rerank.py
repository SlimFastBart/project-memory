import io
import json

from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.rerank import RerankedIndex, rerank
from docsearch.vectors import chunk_text


def mk(i, text="t"):
    return Chunk(id=i, doc_path=i + ".md", doc_title=i, headings=("H",), text=text)


def results(*ids):
    return [Result(mk(i, i), 0.0) for i in ids]


def by_text(table):
    return lambda q, texts: [table[t.split("\n")[1]] for t in texts]


def test_rerank_order_ties_limit_empty():
    res = results("a", "b", "c", "d")
    fake = by_text({"a": 1.0, "b": 3.0, "c": 3.0, "d": 2.0})
    out = rerank("q", res, fake, limit=10)
    assert [r.chunk.id for r in out] == ["b", "c", "d", "a"]
    assert [r.score for r in out] == [3.0, 3.0, 2.0, 1.0]
    assert [r.chunk.id for r in rerank("q", res, fake, limit=2)] == ["b", "c"]
    assert rerank("q", [], fake) == []
    assert rerank("q", res, fake, limit=0) == []


def test_rerank_texts_in_input_order():
    res = results("z", "a", "m")
    seen = []

    def fake(q, texts):
        seen.append((q, list(texts)))
        return [0.0] * len(texts)

    rerank("question", res, fake)
    assert seen == [("question", [chunk_text(r.chunk) for r in res])]


def test_reranked_index_asks_base_for_pool():
    calls = []

    class Base:
        def search(self, query, limit):
            calls.append((query, limit))
            return results("a", "b", "c")

    idx = RerankedIndex(Base(), by_text({"a": 1.0, "b": 2.0, "c": 3.0}), pool=20)
    out = idx.search("q", limit=2)
    assert calls == [("q", 20)]
    assert [r.chunk.id for r in out] == ["c", "b"]


def test_cli_rerank_flag(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.md").write_text("# Hints\n\nUse a type hint here.\n", encoding="utf-8")
    ev = tmp_path / "eval"
    ev.mkdir()
    (ev / "questions.json").write_text(
        json.dumps([{"id": "m1", "question": "type hint", "files": ["a.md"]}]), encoding="utf-8"
    )
    (ev / "holdout.json").write_text("[]", encoding="utf-8")
    calls = []

    def fake(q, texts):
        calls.append(q)
        return [1.0] * len(texts)

    base = ["eval-retrieval", "--corpus", str(corpus), "--eval", str(ev)]
    assert main(base, out=io.StringIO(), reranker=fake) == 0
    assert calls == []
    buf = io.StringIO()
    assert main(base + ["--rerank"], out=buf, reranker=fake) == 0
    assert "Recall@5: 1.000" in buf.getvalue()
    assert calls == ["type hint"]
