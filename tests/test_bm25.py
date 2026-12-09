import math
from pathlib import Path

from docsearch.bm25 import Bm25Index, Result, tokenize
from docsearch.chunking import Chunk, chunk_corpus
from docsearch.corpus import load_corpus


def mk(id, text, headings=()):
    return Chunk(id, "d.md", "D", tuple(headings), text)


def test_tokenize():
    assert tokenize("Hello, World_1! hello") == ["hello", "world_", "hello"]
    assert tokenize("Hello, World_1!") == ["hello", "world_"]


def test_matching_fragment_first():
    idx = Bm25Index([mk("a", "cats and dogs"), mk("b", "apples grow"), mk("c", "rain")])
    res = idx.search("apples")
    assert [r.chunk.id for r in res] == ["b"]
    assert isinstance(res[0], Result)


def test_rare_word_beats_common():
    chunks = [
        mk("a", "common rare"),
        mk("b", "common x"),
        mk("c", "common y"),
        mk("d", "common z"),
    ]
    res = Bm25Index(chunks).search("common rare")
    assert res[0].chunk.id == "a"
    # same tf, same length: rare alone outranks common alone
    res = Bm25Index([mk("r", "rare q"), mk("c", "common q")] + chunks[1:]).search(
        "rare common"
    )
    assert res[0].chunk.id in {"r", "c"}
    ids = [r.chunk.id for r in res]
    assert ids.index("r") < ids.index("c")


def test_shorter_scores_higher():
    idx = Bm25Index([mk("long", "word " + "pad " * 20), mk("short", "word pad")])
    res = idx.search("word")
    assert [r.chunk.id for r in res] == ["short", "long"]
    assert res[0].score > res[1].score


def test_headings_are_indexed():
    idx = Bm25Index([mk("a", "nothing here", ["Security"]), mk("b", "other text")])
    assert [r.chunk.id for r in idx.search("security")] == ["a"]


def test_score_matches_hand_computation():
    chunks = [mk("a", "foo foo bar", ["H"]), mk("b", "bar baz"), mk("c", "qux")]
    # indexed texts: "h foo foo bar" (4), "bar baz" (2), "qux" (1)
    n, avgdl, k1, b = 3, 7 / 3, 1.5, 0.75
    df, tf, dl = 2, 1, 4
    idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
    expected = idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))
    df2, tf2 = 1, 2
    idf2 = math.log(1 + (n - df2 + 0.5) / (df2 + 0.5))
    expected += idf2 * tf2 * (k1 + 1) / (tf2 + k1 * (1 - b + b * dl / avgdl))
    res = Bm25Index(chunks).search("bar foo bar")
    assert abs(res[0].score - expected) < 1e-9
    assert res[0].chunk.id == "a"


def test_filtering_ties_limit_and_empty():
    chunks = [mk("b", "same"), mk("a", "same"), mk("c", "other")]
    idx = Bm25Index(chunks)
    assert [r.chunk.id for r in idx.search("same")] == ["a", "b"]
    assert [r.chunk.id for r in idx.search("same", limit=1)] == ["a"]
    assert idx.search("same", limit=0) == []
    assert idx.search("") == []
    assert idx.search("!!!") == []
    assert Bm25Index([]).search("same") == []


def test_real_corpus_path_parameters():
    root = Path(__file__).resolve().parent.parent / "corpus" / "fastapi"
    idx = Bm25Index(chunk_corpus(load_corpus(root)))
    res = idx.search("path parameters")
    assert res
    assert "path-params" in res[0].chunk.doc_path
