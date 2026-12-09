import pytest
from fastapi.testclient import TestClient

from docsearch.api import create_app
from docsearch.ask import ModelAnswer
from docsearch.cli import main


class FakeIndex:
    def __init__(self):
        self.limits = []

    def search(self, query, limit=5):
        self.limits.append(limit)
        return []


def _runner(prompt):
    return ModelAnswer("fake", 0.0, 0.0)


def _client(corpus_limits):
    uploads, other = FakeIndex(), FakeIndex()
    corpora = {"other": {"index": other}, "uploads": {"index": uploads}}
    app = create_app(other, _runner, corpora=corpora, models=False, corpus_limits=corpus_limits)
    return TestClient(app), uploads, other


def _ask_client(corpus_limits):
    uploads, other = FakeIndex(), FakeIndex()
    corpora = {"other": {"index": other}, "uploads": {"index": uploads}}
    app = create_app(other, _runner, corpora=corpora, corpus_limits=corpus_limits)
    return TestClient(app), uploads, other


def test_1_default_limit_for_corpus():
    c, uploads, _ = _client({"uploads": 8})
    c.get("/search", params={"q": "x", "corpus": "uploads"})
    assert uploads.limits == [8]
    c, uploads, _ = _ask_client({"uploads": 8})
    c.post("/ask", json={"question": "x", "corpus": "uploads"})
    assert uploads.limits == [8]


def test_2_explicit_limit_wins():
    c, uploads, _ = _client({"uploads": 8})
    c.get("/search", params={"q": "x", "corpus": "uploads", "limit": 3})
    assert uploads.limits == [3]
    c, uploads, _ = _ask_client({"uploads": 8})
    c.post("/ask", json={"question": "x", "corpus": "uploads", "limit": 2})
    assert uploads.limits == [2]


def test_3_other_corpus_keeps_global_default():
    c, _, other = _client({"uploads": 8})
    c.get("/search", params={"q": "x", "corpus": "other"})
    assert other.limits == [5]
    c, _, other = _ask_client({"uploads": 8})
    c.post("/ask", json={"question": "x", "corpus": "other"})
    assert other.limits == [5]


def test_4_without_corpus_limits_unchanged():
    c, uploads, _ = _client(None)
    c.get("/search", params={"q": "x", "corpus": "uploads"})
    assert uploads.limits == [5]
    c, uploads, _ = _ask_client(None)
    c.post("/ask", json={"question": "x", "corpus": "uploads"})
    assert uploads.limits == [5]


def _serve(args):
    captured = {}

    def capture(app, host, port):
        captured["app"] = app

    def embedder(texts):
        return [[1.0] for _ in texts]

    code = main(["serve", "--no-model", *args], uvicorn_run=capture, embedder=embedder)
    return code, captured.get("app")


@pytest.mark.parametrize("extra,expected", [([], 8), (["--uploads-limit", "6"], 6)])
def test_5_serve_passes_uploads_limit(tmp_path, monkeypatch, extra, expected):
    seen = {}
    import docsearch.api as api

    real = api.create_app

    def spy(*a, **kw):
        seen.update(kw)
        return real(*a, **kw)

    monkeypatch.setattr(api, "create_app", spy)
    corpus = tmp_path / "docs"
    corpus.mkdir()
    (corpus / "a.md").write_text("# A\n\nalpha.\n", encoding="utf-8")
    code, app = _serve(
        ["--corpus", str(corpus), "--trace", str(tmp_path / "t.jsonl"), "--uploads-dir", str(tmp_path / "u"), *extra]
    )
    assert code == 0
    assert seen["corpus_limits"] == {"uploads": expected}


@pytest.mark.parametrize("value", ["0", "11"])
def test_5b_serve_rejects_bad_uploads_limit(value, capsys):
    code, app = _serve(["--uploads-dir", "x", "--uploads-limit", value])
    assert code == 2 and app is None
    assert "--uploads-limit must be a whole number from 1 to 10" in capsys.readouterr().err
