import io
import json
import sys

from docsearch.bm25 import Bm25Index, Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.hybrid import HybridIndex, rrf
from docsearch.vectors import VectorIndex


def chunk(cid, text="x"):
    return Chunk(cid, cid.split("#")[0], "T", (), text)


def res(cid, score=1.0):
    return Result(chunk(cid), score)


def test_rrf_exact_scores_and_order():
    a = [res("a#0"), res("b#0"), res("c#0")]
    b = [res("b#0"), res("d#0"), res("a#0")]
    out = rrf([a, b], k=60, limit=10)
    expected = {
        "a#0": 1 / 61 + 1 / 63,
        "b#0": 1 / 62 + 1 / 61,
        "c#0": 1 / 63,
        "d#0": 1 / 62,
    }
    assert [r.chunk.id for r in out] == ["b#0", "a#0", "d#0", "c#0"]
    for r in out:
        assert abs(r.score - expected[r.chunk.id]) < 1e-9


def test_fragment_in_both_lists_outranks_single_list():
    both = rrf([[res("x#0")], [res("x#0")]])[0].score
    one = rrf([[res("y#0")], [res("w#0")]])[0].score
    assert both > one
    ids = [r.chunk.id for r in rrf([[res("only#0"), res("c#0")], [res("c#0")]])]
    assert ids == ["c#0", "only#0"]  # c: rank 2 + rank 1 beats only: rank 1


def test_ties_limit_and_empty():
    out = rrf([[res("b#0")], [res("a#0")]], limit=10)
    assert [r.chunk.id for r in out] == ["a#0", "b#0"]
    assert out[0].score == out[1].score
    assert len(rrf([[res("a#0"), res("b#0"), res("c#0")]], limit=2)) == 2
    assert rrf([[res("a#0")]], limit=0) == []
    assert rrf([], limit=5) == []
    assert rrf([[], []], limit=5) == []


def embed(texts):
    out = []
    for t in texts:
        if t == "q":
            out.append([0.0, 0.9, 0.1])
        elif "banana" in t:
            out.append([0.0, 1.0, 0.0])
        elif "alpha" in t:
            out.append([1.0, 0.0, 0.0])
        else:
            out.append([0.0, 0.0, 1.0])
    return out


def small_indexes():
    chunks = [chunk("c1#0", "q alpha"), chunk("c2#0", "banana"), chunk("c3#0", "other")]
    return Bm25Index(chunks), VectorIndex(chunks, embed)


def test_hybrid_search_fuses_and_respects_pool():
    bm25, vectors = small_indexes()
    # bm25 gives [c1]; vectors give [c2, c3, c1]
    full = HybridIndex(bm25, vectors, pool=20).search("q", limit=5)
    assert [r.chunk.id for r in full] == ["c1#0", "c2#0", "c3#0"]
    assert abs(full[0].score - (1 / 61 + 1 / 63)) < 1e-9
    # with pool=1 only c1 (bm25) and c2 (vectors) are used; c3 never appears
    small = HybridIndex(bm25, vectors, pool=1).search("q", limit=5)
    assert [r.chunk.id for r in small] == ["c1#0", "c2#0"]
    assert abs(small[0].score - 1 / 61) < 1e-9


def test_cli_hybrid_prints_report(tmp_path):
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
    buf = io.StringIO()
    argv = ["eval-retrieval", "--retriever", "hybrid", "--corpus", str(corpus),
            "--eval", str(ev), "--cache", str(tmp_path / "v.npz")]
    assert main(argv, out=buf, embedder=embed) == 0
    assert "Recall@5: 1.000" in buf.getvalue()
    assert "MRR:" in buf.getvalue()


def test_no_model_or_process():
    assert "fastembed" not in sys.modules
