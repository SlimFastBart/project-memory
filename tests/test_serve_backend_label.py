from fastapi.testclient import TestClient

from docsearch.api import create_app
from docsearch.ask import ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk


class FakeIndex:
    def search(self, query, limit):
        return [Result(Chunk("d.md#0", "d.md", "T", ("Intro",), "alpha text"), 1.0)]


def _client(**kw):
    made = []

    def factory(model_id):
        made.append(model_id)
        return lambda prompt: ModelAnswer("Use alpha [1].", 0.0, 0.1)

    app = create_app(
        FakeIndex(),
        lambda prompt: ModelAnswer("Use alpha [1].", 0.0, 0.1),
        which=lambda name: "claude",
        list_models=lambda: ["qwen2.5:7b", "nomic-embed-text"],
        runner_factory=factory,
        **kw,
    )
    return TestClient(app), made


def test_037_1_serve_choice_is_the_default_option_and_the_reported_model():
    c, _ = _client(chosen=("ollama", "qwen2.5:7b"))
    data = c.get("/backends").json()
    assert data["default"] == "ollama:qwen2.5:7b"
    assert "ollama:qwen2.5:7b" in [o["id"] for o in data["options"]]
    reply = c.post("/ask", json={"question": "alpha?"}).json()
    assert reply["model"] == "ollama:qwen2.5:7b"


def test_037_2_without_the_argument_claude_is_still_first():
    c, _ = _client()
    assert c.get("/backends").json()["default"] == "claude:haiku"
    assert c.post("/ask", json={"question": "alpha?"}).json()["model"] == "claude:haiku"


def test_037_3_visitor_choice_still_wins():
    c, made = _client(chosen=("ollama", "qwen2.5:7b"))
    reply = c.post("/ask", json={"question": "alpha?", "model": "claude:haiku"}).json()
    assert reply["model"] == "claude:haiku"
    assert made == ["claude:haiku"]


def test_037_4_chosen_model_missing_from_the_listing_is_still_offered():
    c, _ = _client(chosen=("ollama", "other:1b"))
    data = c.get("/backends").json()
    assert data["default"] == "ollama:other:1b"
    assert "ollama:other:1b" in [o["id"] for o in data["options"]]
