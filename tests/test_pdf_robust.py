from pathlib import Path
from types import SimpleNamespace

import numpy as np
from fastapi.testclient import TestClient
from pypdf.errors import LimitReachedError

import docsearch.corpus as corpus
from docsearch.api import create_app
from docsearch.cli import main

ROOT = Path(__file__).parent.parent
OCTET = {"Content-Type": "application/octet-stream"}


class _Page:
    def __init__(self, text):
        self.text = text

    def extract_text(self):
        if isinstance(self.text, Exception):
            raise self.text
        return self.text


def _fake_reader(monkeypatch, pages):
    class Reader:
        def __init__(self, file):
            self.pages = [_Page(p) for p in pages]

    monkeypatch.setattr(corpus, "PdfReader", Reader)


def _load(tmp_path):
    (tmp_path / "book.pdf").write_bytes(b"%PDF-1.1\n")
    return corpus.load_corpus(tmp_path)


def test_1_bad_page_is_skipped(tmp_path, monkeypatch, capsys):
    _fake_reader(monkeypatch, ["alpha", LimitReachedError("x"), "gamma"])
    docs = _load(tmp_path)
    assert len(docs) == 1
    text = docs[0].text
    assert "## Page 1\n\nalpha" in text and "## Page 3\n\ngamma" in text
    assert "## Page 2" not in text
    lines = capsys.readouterr().err.splitlines()
    assert len(lines) == 1
    assert "skipped 1 page(s)" in lines[0] and "LimitReachedError" in lines[0]
    assert "book.pdf" in lines[0]


def test_2_good_pdf_unchanged(tmp_path, monkeypatch, capsys):
    _fake_reader(monkeypatch, ["alpha", "beta"])
    docs = _load(tmp_path)
    assert docs[0].text == "# book\n\n## Page 1\n\nalpha\n\n## Page 2\n\nbeta\n"
    assert capsys.readouterr().err == ""


def test_3_reader_failure_drops_pdf(tmp_path, monkeypatch):
    def broken(file):
        raise ValueError("bad")

    monkeypatch.setattr(corpus, "PdfReader", broken)
    assert _load(tmp_path) == []


def test_4_all_pages_fail(tmp_path, monkeypatch, capsys):
    _fake_reader(monkeypatch, [RuntimeError("a"), RuntimeError("b"), RuntimeError("c")])
    assert _load(tmp_path) == []
    assert "skipped 3 page(s)" in capsys.readouterr().err


def _app(tmp_path, **extra):
    folder = tmp_path / "up"
    folder.mkdir(parents=True)
    sync = lambda: SimpleNamespace(added=[], changed=[], removed=[], embedded=0, reused=0)
    uploads = {"dir": folder, "sync": sync, **extra}
    return TestClient(create_app(object(), lambda p: "", uploads=uploads))


def _post(c, name, body=b"# x\n"):
    return c.post("/upload", params={"name": name}, content=body, headers=OCTET)


def test_5_indexed_key(tmp_path):
    r = _post(_app(tmp_path / "a", contains=lambda n: False), "a.md")
    assert r.status_code == 200
    assert r.json()["indexed"] is False
    assert r.json()["warning"] == "no searchable text was found in this file"

    body = _post(_app(tmp_path / "b", contains=lambda n: True), "a.md").json()
    assert body["indexed"] is True and "warning" not in body

    body = _post(_app(tmp_path / "c"), "a.md").json()
    assert "indexed" not in body and "warning" not in body


def _fake_embedder(texts):
    return np.array([[float(len(t) % 7 + 1), 1.0] for t in texts])


def test_6_serve_reports_indexed(tmp_path):
    captured = {}
    code = main(
        ["serve", "--no-model", "--retriever", "bm25", "--corpus", str(tmp_path / "docs"),
         "--uploads-dir", str(tmp_path / "u"), "--trace", str(tmp_path / "t.jsonl")],
        uvicorn_run=lambda app, host, port: captured.update(app=app),
        embedder=_fake_embedder,
    )
    assert code == 0
    c = TestClient(captured["app"])
    ok = _post(c, "small.md", b"# Small\n\nhello there\n").json()
    assert ok["indexed"] is True and "warning" not in ok
    empty = _post(c, "empty.md", b"   \n\n").json()
    assert empty["indexed"] is False
    assert empty["warning"] == "no searchable text was found in this file"


def test_7_page_source():
    page = (ROOT / "docsearch" / "static" / "index.html").read_text(encoding="utf-8")
    assert "data.warning" in page
    assert "innerHTML" not in page
