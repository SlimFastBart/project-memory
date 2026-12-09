import json
import re
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

from docsearch.api import PAGE, _page_of, create_app
from docsearch.ask import ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.evalset import CORPORA

ROOT = Path(__file__).resolve().parent.parent


class FakeIndex:
    def __init__(self, tag, headings=("doc", "Intro")):
        self.tag, self.headings, self.limits = tag, headings, []

    def search(self, query, limit):
        self.limits.append(limit)
        c = Chunk(f"{self.tag}.md#0", f"{self.tag}.md", "T", self.headings, f"{self.tag} text")
        return [Result(c, 1.0 - i / 10) for i in range(limit)]


class Spy:
    def __init__(self):
        self.calls = []

    def __call__(self, prompt):
        self.calls.append(prompt)
        return ModelAnswer("Use it [1].", 0.0, 0.0)


def _app(spy=None, with_corpora=True):
    a, b = FakeIndex("a"), FakeIndex("b")
    corpora = {
        "a": {"index": a, "title": "Alpha docs", "examples": ["ea1", "ea2"]},
        "b": {"index": b, "title": "Beta docs", "examples": ["eb1"]},
    }
    spy = spy or Spy()
    app = create_app(a, spy, corpora=corpora if with_corpora else None)
    return TestClient(app), spy


def test_1_corpora_endpoint():
    c, _ = _app()
    data = c.get("/corpora").json()
    assert data["default"] == "a"
    assert data["corpora"] == [
        {"name": "a", "title": "Alpha docs", "examples": ["ea1", "ea2"]},
        {"name": "b", "title": "Beta docs", "examples": ["eb1"]},
    ]
    plain, _ = _app(with_corpora=False)
    assert plain.get("/corpora").json() == {"corpora": [], "default": None}


def test_2_search_picks_corpus_and_calls_no_model():
    c, spy = _app()
    r = c.get("/search", params={"q": "alpha"}).json()
    assert r["corpus"] == "a" and r["query"] == "alpha"
    assert r["results"][0]["path"] == "a.md"
    assert set(r["results"][0]) == {"path", "heading", "page", "text", "excerpt", "excerpt_start", "score"}
    assert c.get("/search", params={"q": "alpha", "corpus": "b"}).json()["results"][0]["path"] == "b.md"
    assert spy.calls == []


def test_3_page_number():
    assert _page_of(("doc", "Page 7")) == 7
    assert _page_of(("doc", "Intro")) is None
    assert _page_of(("doc", "Page 7", "Section")) == 7
    assert _page_of(("Page 2", "Page 9", "x")) == 9


def test_4_search_errors_and_limit():
    c, _ = _app()
    r = c.get("/search", params={"q": "x", "corpus": "zzz"})
    assert r.status_code == 400 and r.json() == {"error": "unknown corpus"}
    assert c.get("/search", params={"q": "  "}).status_code in (400, 422)
    assert c.get("/search", params={"q": "x", "limit": 11}).status_code in (400, 422)
    assert c.get("/search", params={"q": "x", "limit": 0}).status_code in (400, 422)
    assert len(c.get("/search", params={"q": "x", "limit": 2}).json()["results"]) <= 2


def test_5_ask_uses_chosen_corpus():
    c, _ = _app()
    r = c.post("/ask", json={"question": "q", "corpus": "b"})
    assert r.status_code == 200
    assert r.json()["sources"][0]["path"] == "b.md"
    assert "page" in r.json()["sources"][0]
    r = c.post("/ask", json={"question": "q", "corpus": "zzz"})
    assert r.status_code == 400 and r.json() == {"error": "unknown corpus"}
    assert c.post("/ask", json={"question": "q"}).json()["sources"][0]["path"] == "a.md"


def test_6_without_corpora():
    c, spy = _app(with_corpora=False)
    assert c.get("/search", params={"q": "x"}).json()["corpus"] is None
    assert c.get("/search", params={"q": "x"}).json()["results"][0]["path"] == "a.md"
    assert c.post("/ask", json={"question": "q"}).json()["answer"] == "Use it [1]."


def _tiny_root(tmp_path):
    root = tmp_path / "root"
    (root / "fastapi").mkdir(parents=True)
    (root / "docker").mkdir()
    (root / "fastapi" / "a.md").write_text("# A\n\nalphaword is here.\n", encoding="utf-8")
    (root / "docker" / "b.md").write_text("# B\n\nbetaword is here.\n", encoding="utf-8")
    (root / "corpora.json").write_text(
        json.dumps({"fastapi": {"title": "Fast title", "examples": ["e1"]}}), encoding="utf-8"
    )
    return root


def _fake_embedder(texts):
    return np.array([[float(len(t) % 7 + 1), 1.0, float(t.count("e") + 1)] for t in texts])


def _serve(args):
    captured = {}

    def capture(app, host, port):
        captured["app"] = app

    code = main(["serve", "--runner", "fake", *args], uvicorn_run=capture, embedder=_fake_embedder)
    return code, captured.get("app")


def test_7_serve_corpora(tmp_path):
    root = _tiny_root(tmp_path)
    trace = str(tmp_path / "trace.jsonl")
    code, app = _serve(["--corpora", "fastapi,docker", "--corpus-root", str(root), "--trace", trace])
    assert code == 0
    c = TestClient(app)
    data = c.get("/corpora").json()
    assert [(x["name"], x["title"]) for x in data["corpora"]] == [("fastapi", "Fast title"), ("docker", "docker")]
    assert data["corpora"][0]["examples"] == ["e1"] and data["corpora"][1]["examples"] == []
    assert c.get("/search", params={"q": "betaword", "corpus": "docker"}).json()["results"][0]["path"] == "b.md"

    cache = tmp_path / "cache" / "v.npz"
    cache.parent.mkdir()
    code, app = _serve(
        ["--corpora", "fastapi,docker", "--corpus-root", str(root), "--trace", trace,
         "--retriever", "vector", "--cache", str(cache)]
    )
    assert code == 0
    assert (cache.parent / "v-fastapi.npz").exists() and (cache.parent / "v-docker.npz").exists()


def test_8_serve_refusals(tmp_path, capsys):
    assert main(["serve", "--runner", "fake", "--corpora", "x"]) == 2
    assert "usage: python -m docsearch serve" in capsys.readouterr().err
    assert main(["serve", "--runner", "fake", "--corpora", "fastapi", "--corpus", "b"]) == 2
    assert "usage: python -m docsearch serve" in capsys.readouterr().err


def test_9_page_strings():
    html = Path(PAGE).read_text(encoding="utf-8")
    assert 'id="corpus"' in html and "/corpora" in html and "/search" in html
    assert "Search only: showing the matching fragments." in html
    assert "FastAPI" not in re.search(r"<title>(.*?)</title>", html).group(1)


def test_10_corpora_json():
    raw = (ROOT / "corpus" / "corpora.json").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    data = json.loads(raw.decode("utf-8"))
    assert set(data) == {"fastapi", "docker", "ustawa", "highway"}
    for name, entry in data.items():
        assert name in CORPORA
        assert entry["title"].strip()
        assert len(entry["examples"]) == 3
