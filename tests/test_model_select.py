import json
from pathlib import Path

from fastapi.testclient import TestClient

from docsearch.api import PAGE, create_app
from docsearch.ask import ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk


class FakeIndex:
    def search(self, query, limit):
        return [Result(Chunk("d.md#0", "d.md", "T", ("Intro",), "alpha text"), 1.0)]


def _client(claude=True, models=(), trace_path=None):
    calls = []
    made = []

    def default_runner(prompt):
        calls.append("injected")
        return ModelAnswer("Use alpha [1].", 0.01, 1.5)

    def factory(model_id):
        made.append(model_id)

        def run(prompt):
            calls.append(model_id)
            return ModelAnswer("Use alpha [1].", 0.01, 1.5)

        return run

    app = create_app(
        FakeIndex(),
        default_runner,
        trace_path=trace_path,
        which=lambda name: "claude" if claude else None,
        list_models=lambda: list(models),
        runner_factory=factory,
    )
    return TestClient(app), calls, made


def test_034_1_backends_with_claude_and_two_ollama_models():
    c, _, _ = _client(models=["qwen2.5:7b", "nomic-embed-text"])
    data = c.get("/backends").json()
    assert [o["id"] for o in data["options"]] == ["claude:haiku", "claude:default", "ollama:qwen2.5:7b"]
    assert data["options"][2]["label"] == "qwen2.5:7b (local)"
    assert data["default"] == "claude:haiku"


def test_034_2_backends_without_claude():
    c, _, _ = _client(claude=False, models=["qwen2.5:7b", "nomic-embed-text"])
    data = c.get("/backends").json()
    assert [o["id"] for o in data["options"]] == ["ollama:qwen2.5:7b"]
    assert data["default"] == "ollama:qwen2.5:7b"


def test_034_3_backends_with_nothing():
    c, _, _ = _client(claude=False)
    assert c.get("/backends").json() == {"options": [], "default": None}


def test_034_4_ask_with_listed_model_uses_its_runner():
    c, calls, made = _client(models=["qwen2.5:7b"])
    for _ in range(2):
        r = c.post("/ask", json={"question": "What is alpha?", "model": "ollama:qwen2.5:7b"})
        assert r.status_code == 200
        assert r.json()["model"] == "ollama:qwen2.5:7b"
    assert calls == ["ollama:qwen2.5:7b"] * 2
    assert made == ["ollama:qwen2.5:7b"]  # created once, reused


def test_034_5_unknown_model_is_400_and_calls_nothing():
    c, calls, made = _client()
    r = c.post("/ask", json={"question": "What is alpha?", "model": "nope"})
    assert r.status_code == 400
    assert r.json() == {"error": "unknown model"}
    assert calls == [] and made == []


def test_034_6_ask_without_model_uses_default():
    c, calls, _ = _client(models=["qwen2.5:7b"])
    r = c.post("/ask", json={"question": "What is alpha?"})
    assert r.status_code == 200
    assert r.json()["model"] == "claude:haiku"
    assert calls == ["injected"]  # the server's own runner is the default's runner


def test_034_7_trace_line_has_model_id(tmp_path):
    path = tmp_path / "trace.jsonl"
    c, _, _ = _client(models=["qwen2.5:7b"], trace_path=path)
    c.post("/ask", json={"question": "What is alpha?", "model": "claude:default"})
    line = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    assert line["model"] == "claude:default"


def test_034_8_page_has_model_select_and_script():
    html = Path(PAGE).read_text(encoding="utf-8")
    assert '<select id="model"' in html
    assert 'fetch("/backends")' in html
    assert "payload.model = modelSelect.value" in html
    assert 'createElement("option")' in html and "textContent" in html
    assert "innerHTML" not in html
    assert "http://" not in html and "https://" not in html
