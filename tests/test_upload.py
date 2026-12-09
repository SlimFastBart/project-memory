from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from docsearch.api import create_app
from docsearch.cli import main

ROOT = Path(__file__).parent.parent
OCTET = {"Content-Type": "application/octet-stream"}
TINY_PDF = b"%PDF-1.1\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def _runner(prompt):
    raise AssertionError("no model")


def _app(tmp_path, max_bytes=1024):
    calls = []

    def sync():
        calls.append(1)
        return SimpleNamespace(added=["a"], changed=["b", "c"], removed=[], embedded=1, reused=0)

    folder = tmp_path / "up"
    folder.mkdir()
    app = create_app(
        object(), _runner, uploads={"dir": folder, "sync": sync, "max_bytes": max_bytes}
    )
    return TestClient(app), folder, calls


def _post(client, name, body):
    return client.post("/upload", params={"name": name}, content=body, headers=OCTET)


def test_1_disabled_by_default():
    c = TestClient(create_app(object(), _runner))
    assert c.post("/upload", params={"name": "a.md"}, content=b"x", headers=OCTET).status_code == 404
    assert c.delete("/upload", params={"name": "a.md"}).status_code == 404
    assert c.get("/uploads").status_code == 404
    assert c.get("/upload-info").json() == {"enabled": False}


def test_2_upload_markdown(tmp_path):
    c, folder, calls = _app(tmp_path)
    info = c.get("/upload-info").json()
    assert info == {"enabled": True, "max_mb": 0, "extensions": [".md", ".pdf"]}
    r = _post(c, "notes.md", b"# Notes\n\nhello\n")
    assert r.status_code == 200
    assert r.json() == {"ok": True, "name": "notes.md", "added": 1, "changed": 2, "removed": 0}
    assert (folder / "notes.md").read_bytes() == b"# Notes\n\nhello\n"
    assert len(calls) == 1
    assert c.get("/uploads").json() == {"files": ["notes.md"]}


def test_3_content_and_name_rules(tmp_path):
    c, folder, calls = _app(tmp_path)
    assert _post(c, "doc.PDF", TINY_PDF).status_code == 200
    assert (folder / "doc.PDF").read_bytes() == TINY_PDF

    r = _post(c, "bad.pdf", b"hello")
    assert (r.status_code, r.json()) == (400, {"error": "not a pdf"})
    r = _post(c, "bad.md", b"\xff\xfe\xfa")
    assert (r.status_code, r.json()) == (400, {"error": "not utf-8"})
    for name in ("a.txt", "a$b.md", "", "noext", "dir/"):
        r = _post(c, name, b"x")
        assert (r.status_code, r.json()) == (400, {"error": "unsupported file name"}), name

    r = _post(c, "../evil.md", b"# x\n")
    assert r.status_code == 200 and r.json()["name"] == "evil.md"
    r = _post(c, "..\\sub\\win.md", b"# x\n")
    assert r.status_code == 200 and r.json()["name"] == "win.md"
    assert (folder / "evil.md").exists() and not (tmp_path / "evil.md").exists()
    assert sorted(p.name for p in folder.iterdir()) == ["doc.PDF", "evil.md", "win.md"]
    assert _post(c, "..", b"x").status_code == 400


def test_4_size_and_empty(tmp_path):
    c, folder, calls = _app(tmp_path, max_bytes=10)
    r = _post(c, "big.md", b"x" * 11)
    assert (r.status_code, r.json()) == (413, {"error": "file too large"})
    assert list(folder.iterdir()) == [] and calls == []
    assert _post(c, "ok.md", b"x" * 10).status_code == 200
    assert _post(c, "empty.md", b"").status_code == 400
    assert not (folder / "empty.md").exists()


def test_5_delete(tmp_path):
    c, folder, calls = _app(tmp_path)
    _post(c, "a.md", b"# a\n")
    r = c.delete("/upload", params={"name": "a.md"})
    assert r.status_code == 200 and r.json() == {"ok": True, "removed": 0}
    assert not (folder / "a.md").exists() and len(calls) == 2
    assert c.delete("/upload", params={"name": "a.md"}).status_code == 404
    assert c.delete("/upload", params={"name": "a$.md"}).status_code == 400
    outside = tmp_path / "outside.md"
    outside.write_text("keep", encoding="utf-8")
    assert c.delete("/upload", params={"name": "../outside.md"}).status_code == 404
    assert outside.exists()


def _fake_embedder(texts):
    return np.array([[float(len(t) % 7 + 1), 1.0] for t in texts])


def _serve(args):
    captured = {}

    def capture(app, host, port):
        captured["app"] = app

    code = main(["serve", "--no-model", *args], uvicorn_run=capture, embedder=_fake_embedder)
    return code, captured.get("app")


def test_6_serve_uploads_dir(tmp_path):
    root = tmp_path / "root"
    (root / "fastapi").mkdir(parents=True)
    (root / "fastapi" / "a.md").write_text("# A\n\nalphaword here.\n", encoding="utf-8")
    folder = tmp_path / "uploads"
    code, app = _serve(
        ["--corpora", "fastapi", "--corpus-root", str(root), "--uploads-dir", str(folder),
         "--trace", str(tmp_path / "t.jsonl")]
    )
    assert code == 0
    c = TestClient(app)
    assert c.get("/upload-info").json()["enabled"] is True
    assert c.get("/upload-info").json()["max_mb"] == 20
    titles = {x["name"]: x["title"] for x in c.get("/corpora").json()["corpora"]}
    assert titles["uploads"] == "Your uploads"
    assert c.get("/search", params={"q": "zyxwordq", "corpus": "uploads"}).json()["results"] == []

    assert _post(c, "mine.md", b"# Mine\n\nThe zyxwordq is unique.\n").status_code == 200
    assert _post(c, "other.md", b"# Other\n\nnothing special here.\n").status_code == 200
    results = c.get("/search", params={"q": "zyxwordq", "corpus": "uploads"}).json()["results"]
    assert results[0]["path"] == "mine.md"
    assert c.get("/search", params={"q": "zyxwordq", "corpus": "fastapi"}).json()["results"] == []
    assert (folder / ".state").is_dir()


def test_6b_serve_uploads_dir_without_corpora(tmp_path):
    corpus = tmp_path / "docs"
    corpus.mkdir()
    (corpus / "a.md").write_text("# A\n\nalphaword here.\n", encoding="utf-8")
    code, app = _serve(
        ["--corpus", str(corpus), "--uploads-dir", str(tmp_path / "u"), "--trace", str(tmp_path / "t.jsonl")]
    )
    assert code == 0
    names = [x["name"] for x in TestClient(app).get("/corpora").json()["corpora"]]
    assert names == ["docs", "uploads"]


@pytest.mark.parametrize("value", ["0", "abc", "-1"])
def test_7_bad_max_upload_mb(value, capsys):
    code, app = _serve(["--uploads-dir", "x", "--max-upload-mb", value])
    assert code == 2 and app is None
    assert "usage:" in capsys.readouterr().err


def test_8_compose_files():
    text = (ROOT / "docker-compose.upload.yml").read_text(encoding="utf-8")
    try:
        import yaml
    except ImportError:
        yaml = None
    if yaml:
        data = yaml.safe_load(text)
        service = data["services"]["docsearch"]
        assert any(v.endswith(":/data/uploads") for v in service["volumes"])
        assert "uploads" in data["volumes"]
        assert "--uploads-dir" in service["command"] and "--no-model" in service["command"]
        assert "8080:8000" in service["ports"]
    else:
        assert ":/data/uploads" in text and "volumes:" in text
        assert "--uploads-dir" in text and "--no-model" in text
    assert "upload" not in (ROOT / "docker-compose.yml").read_text(encoding="utf-8").lower()


def test_9_page_source():
    page = (ROOT / "docsearch" / "static" / "index.html").read_text(encoding="utf-8")
    for needle in ("/upload-info", '"/upload', "Add file", "Remove", "/uploads"):
        assert needle in page, needle
    guard = "if (!info.enabled) return;"
    assert guard in page
    assert page.index(guard) < page.index("uploadBox.hidden = false")
    assert 'id="upload-box" class="upload" hidden' in page
    assert "<script src" not in page


def test_10_readme():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docker-compose.upload.yml" in readme and "authentication" in readme
    assert "Add your own files in the browser" in readme and "--uploads-dir" in readme
