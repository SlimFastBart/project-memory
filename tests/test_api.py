from fastapi.testclient import TestClient

from docsearch.api import create_app
from docsearch.ask import REFUSAL, ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main


class FakeIndex:
    def __init__(self):
        self.limits = []

    def search(self, query, limit):
        self.limits.append(limit)
        c = Chunk("d.md#0", "d.md", "T", ("Intro", "Types"), "alpha text")
        return [Result(c, 1.0)]


def _client(text="Use alpha [1].", index=None, runner=None):
    runner = runner or (lambda prompt: ModelAnswer(text, 0.01, 1.5))
    return TestClient(create_app(index or FakeIndex(), runner))


def test_health():
    r = _client().get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_ask_returns_answer_and_sources():
    r = _client().post("/ask", json={"question": "What is alpha?"})
    assert r.status_code == 200
    assert r.json() == {
        "answer": "Use alpha [1].",
        "answer_blocks": [
            {
                "type": "paragraph",
                "spans": [
                    {"type": "text", "value": "Use alpha "},
                    {"type": "cite", "value": "1"},
                    {"type": "text", "value": "."},
                ],
            }
        ],
        "refused": False,
        "terms": ["alpha"],
        "sources": [{"path": "d.md", "heading": "Intro > Types", "page": None, "text": "alpha text", "excerpt": "alpha text", "excerpt_start": 0}],
        "cost_usd": 0.01,
        "seconds": 1.5,
        "model": None,  # no backend detected in tests: the injected runner answers
    }


def test_refusal_is_flagged_with_200():
    r = _client(REFUSAL).post("/ask", json={"question": "What is beta?"})
    assert r.status_code == 200
    assert r.json()["refused"] is True


def test_marked_refusal_is_flagged_without_marker_and_counted():
    from docsearch.promtext import Metrics

    metrics = Metrics()
    c = TestClient(create_app(FakeIndex(), lambda p: ModelAnswer("NO_ANSWER: Nie wiem.", 0, 0), metrics=metrics))
    body = c.post("/ask", json={"question": "Co to beta?"}).json()
    assert body["refused"] is True and body["answer"] == "Nie wiem."
    assert "docsearch_refusals_total 1" in c.get("/metrics").text


def test_invalid_input_is_422():
    c = _client()
    assert c.post("/ask", json={"question": ""}).status_code == 422
    assert c.post("/ask", json={"question": "  \n"}).status_code == 422
    assert c.post("/ask", json={"question": "q", "limit": 0}).status_code == 422
    assert c.post("/ask", json={"question": "q", "limit": 11}).status_code == 422
    idx = FakeIndex()
    assert _client(index=idx).post("/ask", json={"question": "q", "limit": 3}).status_code == 200
    assert idx.limits == [3]


def test_runner_failure_is_502_without_details():
    def boom(prompt):
        raise RuntimeError("secret stderr")

    r = _client(runner=boom).post("/ask", json={"question": "q"})
    assert r.status_code == 502
    assert r.json() == {"detail": "model call failed"}
    assert "secret" not in r.text


def test_serve_calls_uvicorn_run(tmp_path):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    calls = []

    def fake_run(app, **kw):
        calls.append((app, kw))

    code = main(
        ["serve", "--corpus", str(tmp_path), "--host", "0.0.0.0", "--port", "9000"],
        runner=lambda p: ModelAnswer("x", 0.0, 0.0),
        uvicorn_run=fake_run,
    )
    assert code == 0
    assert len(calls) == 1
    assert calls[0][1] == {"host": "0.0.0.0", "port": 9000}


def _metric(client, name):
    for line in client.get("/metrics").text.splitlines():
        if line.startswith(name + " "):
            return float(line.split()[1])
    raise AssertionError(name)


def test_metrics_count_ask_refusal_and_error():
    ok = _client()
    ok.post("/ask", json={"question": "q"})
    assert _metric(ok, "docsearch_questions_total") == 1
    assert _metric(ok, "docsearch_refusals_total") == 0

    refusing = _client(REFUSAL)
    refusing.post("/ask", json={"question": "q"})
    assert _metric(refusing, "docsearch_refusals_total") == 1

    def boom(prompt):
        raise RuntimeError("x")

    failing = _client(runner=boom)
    failing.post("/ask", json={"question": "q"})
    assert _metric(failing, "docsearch_errors_total") == 1
    assert _metric(failing, "docsearch_questions_total") == 1


def test_trace_path_gets_one_line_per_ask(tmp_path):
    path = tmp_path / "t.jsonl"
    runner = lambda p: ModelAnswer("Use alpha [1].", 0.01, 1.5)
    c = TestClient(create_app(FakeIndex(), runner, trace_path=path))
    c.post("/ask", json={"question": "secret question"})
    assert len(path.read_text(encoding="utf-8").splitlines()) == 1
    c.post("/ask", json={"question": "again"})
    assert len(path.read_text(encoding="utf-8").splitlines()) == 2
    assert "secret" not in path.read_text(encoding="utf-8")


def test_metrics_content_type():
    r = _client().get("/metrics")
    assert r.headers["content-type"] == "text/plain; version=0.0.4"
