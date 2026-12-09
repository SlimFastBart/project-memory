from fastapi.testclient import TestClient

from docsearch import cli
from docsearch.api import create_app
from docsearch.cli import main

from test_multi_corpus import FakeIndex, Spy, _tiny_root


def _client(**kw):
    spy = Spy()
    a = FakeIndex("a")
    return TestClient(create_app(a, spy, corpora={"a": {"index": a}}, **kw)), spy


def test_1_models_false():
    c, spy = _client(models=False)
    assert c.get("/backends").json() == {"options": [], "default": None}
    r = c.post("/ask", json={"question": "q"})
    assert r.status_code == 503 and r.json() == {"error": "no answer model is available"}
    assert spy.calls == []
    assert c.get("/search", params={"q": "x"}).json()["results"][0]["path"] == "a.md"


def test_2_default_unchanged():
    c, spy = _client(which=lambda n: None, list_models=lambda: [])
    assert c.get("/backends").json() == {"options": [], "default": None}
    assert c.post("/ask", json={"question": "q"}).status_code == 200
    assert len(spy.calls) == 1
    c2, _ = _client(which=lambda n: "/bin/claude", list_models=lambda: [])
    assert c2.get("/backends").json()["options"]


def _serve_no_model(tmp_path, monkeypatch, extra=()):
    built = []
    monkeypatch.setattr(cli, "_make_backend_runner", lambda *a: built.append(a))
    monkeypatch.setattr(cli, "_resolve_model", lambda *a: built.append(a))
    root = _tiny_root(tmp_path)
    captured = {}

    def capture(app, host, port):
        captured["app"] = app

    code = main(
        ["serve", "--no-model", "--corpora", "fastapi,docker", "--corpus-root", str(root),
         "--trace", str(tmp_path / "t.jsonl"), *extra],
        uvicorn_run=capture,
    )
    return code, captured.get("app"), built


def test_3_serve_no_model(tmp_path, monkeypatch, capsys):
    code, app, built = _serve_no_model(tmp_path, monkeypatch)
    assert code == 0
    assert "docsearch serve: no answer model, search only" in capsys.readouterr().out
    c = TestClient(app)
    assert c.get("/backends").json() == {"options": [], "default": None}
    assert c.get("/search", params={"q": "betaword", "corpus": "docker"}).json()["results"]
    assert built == []


def test_4_no_model_ignores_runner(tmp_path, monkeypatch):
    code, app, built = _serve_no_model(tmp_path, monkeypatch, ["--runner", "claude"])
    assert code == 0 and app is not None and built == []
    assert TestClient(app).post("/ask", json={"question": "q"}).status_code == 503
