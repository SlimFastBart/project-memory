"""Edge cases of the upload, ask and search endpoints (task 034). Fakes only: no model, no network."""
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from docsearch.api import create_app
from docsearch.ask import ModelAnswer
from docsearch.cli import main

OCTET = {"Content-Type": "application/octet-stream"}
TINY_PDF = b"%PDF-1.1\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def _runner(prompt):
    return ModelAnswer("Use alpha [1].", 0.0, 0.0)


def _fake_embedder(texts):
    return np.array([[float(len(t) % 7 + 1), 1.0] for t in texts])


def _fake_app(tmp_path, max_bytes=1024):
    folder = tmp_path / "up"
    folder.mkdir()
    state = {"n": 0}

    def sync():
        # first sync of a name adds, later ones report a change
        names = sorted(p.name for p in folder.iterdir())
        report = SimpleNamespace(added=[], changed=[], removed=[], embedded=0, reused=0)
        report.added = names if state["n"] == 0 else []
        report.changed = [] if state["n"] == 0 else names
        state["n"] += 1
        return report

    app = create_app(object(), _runner, uploads={"dir": folder, "sync": sync, "max_bytes": max_bytes})
    return TestClient(app), folder


def _real_app(tmp_path):
    """A served app with a real BM25 index over an uploads folder; fake embedder and runner."""
    corpus = tmp_path / "docs"
    corpus.mkdir()
    (corpus / "base.md").write_text("# Base\n\nbasewordq lives here.\n", encoding="utf-8")
    captured = {}
    code = main(
        ["serve", "--corpus", str(corpus), "--uploads-dir", str(tmp_path / "u"), "--trace", str(tmp_path / "t.jsonl")],
        runner=_runner,
        uvicorn_run=lambda app, host, port: captured.update(app=app),
        embedder=_fake_embedder,
    )
    assert code == 0
    return TestClient(captured["app"]), tmp_path / "u"


def _post(client, name, body, **kw):
    params = {} if name is None else {"name": name}
    return client.post("/upload", params=params, content=body, headers=OCTET, **kw)


# ---- upload names ----

@pytest.mark.parametrize("name", ["../x.md", "..\\x.md", "/etc/x.md", "C:\\x.md"])
def test_1_traversal_and_absolute_names_stay_in_folder(tmp_path, name):
    c, folder = _fake_app(tmp_path)
    r = _post(c, name, b"# x\n")
    assert r.status_code == 200 and r.json()["name"] == "x.md"
    assert [p.name for p in folder.iterdir()] == ["x.md"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["up"]
    assert not (tmp_path / "x.md").exists()


def test_2_name_length_limit(tmp_path):
    c, folder = _fake_app(tmp_path)
    ok = "a" * 97 + ".md"
    assert len(ok) == 100 and _post(c, ok, b"# x\n").status_code == 200
    too_long = "a" * 98 + ".md"
    assert len(too_long) == 101
    r = _post(c, too_long, b"# x\n")
    assert (r.status_code, r.json()) == (400, {"error": "unsupported file name"})
    assert [p.name for p in folder.iterdir()] == [ok]


def test_3_double_extension_is_refused(tmp_path):
    c, folder = _fake_app(tmp_path)
    r = _post(c, "a.md.exe", b"# x\n")
    assert (r.status_code, r.json()) == (400, {"error": "unsupported file name"})
    assert list(folder.iterdir()) == []


def test_4_space_and_dots_are_allowed(tmp_path):
    c, folder = _fake_app(tmp_path)
    assert _post(c, "my notes v1.md", b"# x\n").json()["name"] == "my notes v1.md"
    assert (folder / "my notes v1.md").is_file()


def test_5_polish_letter_is_refused_cleanly(tmp_path):
    c, folder = _fake_app(tmp_path)
    r = _post(c, "zażółć.md", b"# x\n")
    assert (r.status_code, r.json()) == (400, {"error": "unsupported file name"})
    assert list(folder.iterdir()) == []


def test_6_no_name_parameter(tmp_path):
    c, folder = _fake_app(tmp_path)
    r = _post(c, None, b"# x\n")
    assert (r.status_code, r.json()) == (400, {"error": "unsupported file name"})
    assert list(folder.iterdir()) == []


def test_7_upper_case_md(tmp_path):
    c, folder = _fake_app(tmp_path)
    assert _post(c, "NOTES.MD", b"# x\n").status_code == 200
    assert [p.name for p in folder.iterdir()] == ["NOTES.MD"]
    assert c.get("/uploads").json() == {"files": ["NOTES.MD"]}


# ---- upload bodies ----

def test_8_over_limit_without_content_length(tmp_path):
    c, folder = _fake_app(tmp_path, max_bytes=10)

    def chunks():
        yield b"x" * 6
        yield b"x" * 5

    r = c.post("/upload", params={"name": "big.md"}, content=chunks(), headers=OCTET)
    assert "content-length" not in r.request.headers
    assert (r.status_code, r.json()) == (413, {"error": "file too large"})
    assert list(folder.iterdir()) == []

    def exact():
        yield b"x" * 5
        yield b"x" * 5

    assert c.post("/upload", params={"name": "ok.md"}, content=exact(), headers=OCTET).status_code == 200


def test_9_pdf_without_readable_page_warns(tmp_path):
    c, folder = _real_app(tmp_path)
    r = _post(c, "empty.pdf", TINY_PDF)
    assert r.status_code == 200
    body = r.json()
    assert body["indexed"] is False
    assert body["warning"] == "no searchable text was found in this file"


def test_10_whitespace_only_markdown(tmp_path):
    c, folder = _real_app(tmp_path)
    r = _post(c, "blank.md", b" \n\t\n  \n")
    assert r.status_code == 200
    assert r.json()["indexed"] is False and "warning" in r.json()


# ---- upload behaviour ----

def test_11_same_name_twice_is_a_change(tmp_path):
    c, folder = _real_app(tmp_path)
    first = _post(c, "same.md", b"# One\n\nfirstwordq here.\n").json()
    assert (first["added"], first["changed"]) == (1, 0)
    second = _post(c, "same.md", b"# Two\n\nsecondwordq here.\n").json()
    assert (second["added"], second["changed"]) == (0, 1)
    assert [p.name for p in folder.iterdir() if p.is_file()] == ["same.md"]


def test_12_delete_missing_file_is_404(tmp_path):
    c, folder = _fake_app(tmp_path)
    r = c.delete("/upload", params={"name": "nothere.md"})
    assert (r.status_code, r.json()) == (404, {"error": "not found"})


def test_13_delete_then_nothing_is_found(tmp_path):
    c, folder = _real_app(tmp_path)
    _post(c, "gone.md", b"# Gone\n\nzyxwordq is unique.\n")
    hit = c.get("/search", params={"q": "zyxwordq", "corpus": "uploads"}).json()["results"]
    assert [h["path"] for h in hit] == ["gone.md"]
    assert c.delete("/upload", params={"name": "gone.md"}).status_code == 200
    assert c.get("/search", params={"q": "zyxwordq", "corpus": "uploads"}).json()["results"] == []
    asked = c.post("/ask", json={"question": "zyxwordq", "corpus": "uploads"})
    assert asked.status_code == 200
    assert all(s["path"] != "gone.md" for s in asked.json()["sources"])


# ---- ask and search ----

def test_14_blank_questions_rejected():
    c = TestClient(create_app(object(), _runner))
    for q in ("", " ", "\t \n"):
        assert c.post("/ask", json={"question": q}).status_code in (400, 422), repr(q)


def test_15_limit_bounds_rejected():
    c = TestClient(create_app(object(), _runner))
    for limit in (0, 11):
        assert c.post("/ask", json={"question": "q", "limit": limit}).status_code in (400, 422)
        assert c.get("/search", params={"q": "q", "limit": limit}).status_code in (400, 422)


def test_16_unknown_corpus_and_model(tmp_path):
    c, _ = _real_app(tmp_path)
    r = c.post("/ask", json={"question": "q", "corpus": "nope"})
    assert (r.status_code, r.json()) == (400, {"error": "unknown corpus"})
    r = c.post("/ask", json={"question": "q", "model": "claude:nope"})
    assert (r.status_code, r.json()) == (400, {"error": "unknown model"})


def test_17_very_long_question_does_not_crash(tmp_path):
    c, _ = _real_app(tmp_path)
    q = "basewordq " * 500
    assert len(q) >= 5000
    assert c.post("/ask", json={"question": q}).status_code == 200
    assert c.get("/search", params={"q": q}).status_code == 200


@pytest.mark.parametrize("q", ["?!?!", "...", "---", "()[]{}*"])
def test_18_punctuation_only_question(tmp_path, q):
    c, _ = _real_app(tmp_path)
    assert c.post("/ask", json={"question": q}).status_code == 200
    assert c.get("/search", params={"q": q}).status_code == 200


def test_19_search_blank_q_without_corpora():
    c = TestClient(create_app(object(), _runner))
    for q in ("", "   "):
        r = c.get("/search", params={"q": q})
        assert (r.status_code, r.json()) == (400, {"error": "query must not be empty"})
