from pathlib import Path

from fastapi.testclient import TestClient

from docsearch.api import create_app
from docsearch.ask import ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk, chunk_corpus
from docsearch.corpus import load_corpus
from docsearch.bm25 import tokenize
from docsearch.excerpt import STOPWORDS, best_excerpt, query_terms

ROOT = Path(__file__).resolve().parent.parent


def _chunks(name, prefix):
    return chunk_corpus(load_corpus(ROOT / "corpus" / name, prefix=prefix))


def test_1_matching_middle_sentence():
    first = "Alpha beta gamma delta. " * 6
    second = "The wombat burrow depth matters here. "
    third = "Closing remarks about nothing. "
    text = first + second + third + "More filler words follow. " * 10
    ex, off = best_excerpt(text, "wombat burrow depth")
    assert off == len(first) > 0
    assert ex.startswith("… The wombat burrow depth matters here.")
    assert "Closing remarks" in ex


def test_2_highway_tread_depth():
    chunks = [c for c in _chunks("highway", "highway/") if "tread depth of at least 1.6mm" in " ".join(c.text.split())]
    assert chunks
    ex, _ = best_excerpt(chunks[0].text, "minimum tyre tread depth for a car")
    assert "1.6mm" in ex and not ex.startswith("Window tints")


def test_3_no_overlap_short_and_limit():
    text = "Lorem ipsum dolor sit amet. " * 30
    ex, off = best_excerpt(text, "zebra quagga")
    assert off == 0 and not ex.startswith("…") and len(ex) <= 280 + 4
    assert text.startswith(ex[:-2])
    assert best_excerpt("Short text.", "short") == ("Short text.", 0)
    ex, off = best_excerpt("word " * 200 + "needle here. " + "tail " * 200, "needle")
    assert len(ex) <= 280 + 4


def test_4_numbered_items_polish():
    text = "2. Pierwszy ustep. " * 3 + "3. Przepisu ust. 2 nie stosuje sie. " * 2 + "x " * 300
    ex, _ = best_excerpt(text, "przepisu stosuje")
    assert "3. Przepisu" in ex
    chunks = [c for c in _chunks("ustawa", "ustawa/") if any("Page 26" in h for h in c.headings)]
    assert chunks
    hits = [best_excerpt(c.text, "zmiana pasa ruchu")[0] for c in chunks]
    assert any("pasa ruchu" in h for h in hits)


class _Index:
    def search(self, query, limit):
        text = "Filler sentence one. " * 20 + "The tyre tread must be deep. " + "Other filler here. " * 20
        return [Result(Chunk("d.md#0", "d.md", "T", ("A", "## Page 3"), text), 1.0)]


def test_5_api_keys():
    c = TestClient(create_app(_Index(), lambda p: ModelAnswer("Yes [1].", 0.0, 0.1)))
    src = c.post("/ask", json={"question": "tyre tread"}).json()["sources"][0]
    res = c.get("/search", params={"q": "tyre tread"}).json()["results"][0]
    for item in (src, res):
        assert item["excerpt_start"] > 0
        assert "The tyre tread must be deep." in item["excerpt"]
        assert item["text"].startswith("Filler sentence one.") and len(item["text"]) > 280


def test_7_query_terms_english():
    got = query_terms("What is the minimum tyre tread depth for a car?")
    assert got == tokenize("minimum tyre tread depth car")
    assert query_terms("a the of") == ["the"]
    assert query_terms("") == []


def test_8_query_terms_polish():
    got = query_terms("Co musi zrobić kierujący przed zmianą pasa ruchu?")
    for w in ("kierujący", "zmianą", "pasa", "ruchu"):
        assert tokenize(w)[0] in got
    assert "co" not in got and "co" in STOPWORDS


def test_9_highway_excerpt_skips_filler():
    chunks = [c for c in _chunks("highway", "highway/") if "tread depth of at least 1.6mm" in " ".join(c.text.split())]
    ex, _ = best_excerpt(chunks[0].text, "What is the minimum tyre tread depth for a car?")
    low = ex.lower()
    assert "1.6mm" in ex
    assert sum(w in low for w in ("tread", "depth", "tyre")) >= 2


def test_10_terms_in_api():
    c = TestClient(create_app(_Index(), lambda p: ModelAnswer("Yes [1].", 0.0, 0.1)))
    want = query_terms("the tyre tread")
    assert want == ["tyre", "tread"]
    assert c.get("/search", params={"q": "the tyre tread"}).json()["terms"] == want
    ask = c.post("/ask", json={"question": "the tyre tread"}).json()
    assert ask["terms"] == want and "sources" in ask and "answer" in ask
