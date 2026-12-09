import io
import json

import pytest
from fastapi.testclient import TestClient

import docsearch.api as api
import docsearch.cli as cli
from docsearch.api import create_app, resolve_prompt_style
from docsearch.ask import NO_ANSWER, REFUSAL, ModelAnswer, build_prompt
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.evalset import Question

QUESTION = "What is alpha?"


def _results():
    return [Result(Chunk("d.md#0", "d.md", "T", ("Intro",), "alpha text"), 2.0)]


class Index:
    def search(self, query, limit):
        return _results()


def _recorder():
    seen = []

    def runner(prompt):
        seen.append(prompt)
        return ModelAnswer("Alpha is text [1].", 0.0, 0.0)

    return seen, runner


CLASSIC = build_prompt(QUESTION, _results())
QFIRST = build_prompt(QUESTION, _results(), style="question-first")


def test_1_resolve_prompt_style():
    assert resolve_prompt_style("auto", "ollama:qwen2.5:7b") == "question-first"
    assert resolve_prompt_style("auto", "claude:haiku") == "classic"
    assert resolve_prompt_style("auto", "claude:default") == "classic"
    for model in ("ollama:x", "claude:haiku"):
        assert resolve_prompt_style("classic", model) == "classic"
        assert resolve_prompt_style("question-first", model) == "question-first"
    with pytest.raises(ValueError):
        resolve_prompt_style("nope", "claude:haiku")


def test_2_ask_endpoint_resolves_per_model():
    seen, runner = _recorder()

    def app(which, models):
        return TestClient(
            create_app(
                Index(), runner, prompt_style="auto", which=which, list_models=lambda: models,
                runner_factory=lambda model_id: runner,
            )
        )

    both = app(lambda name: "/usr/bin/claude", ["qwen2.5:7b"])
    assert both.post("/ask", json={"question": QUESTION, "model": "ollama:qwen2.5:7b"}).status_code == 200
    assert both.post("/ask", json={"question": QUESTION, "model": "claude:haiku"}).status_code == 200
    assert both.post("/ask", json={"question": QUESTION}).status_code == 200  # default backend: claude
    assert seen == [QFIRST, CLASSIC, CLASSIC]

    seen.clear()
    local_only = app(lambda name: None, ["qwen2.5:7b"])  # default backend: ollama
    assert local_only.post("/ask", json={"question": QUESTION}).status_code == 200
    assert seen == [QFIRST]

    with pytest.raises(ValueError):
        create_app(Index(), runner, prompt_style="nope")


def test_3_cli_defaults(tmp_path, monkeypatch):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    styles = []
    real = api.create_app
    monkeypatch.setattr(api, "create_app", lambda *a, **kw: (styles.append(kw["prompt_style"]), real(*a, **kw))[1])
    seen, runner = _recorder()
    run = lambda app, **kw: None
    assert main(["serve", "--corpus", str(tmp_path), "--trace", str(tmp_path / "t.jsonl")],
                runner=runner, uvicorn_run=run) == 0
    assert main(["serve", "--corpus", str(tmp_path), "--trace", str(tmp_path / "t.jsonl"),
                 "--prompt-style", "classic"], runner=runner, uvicorn_run=run) == 0
    assert styles == ["auto", "classic"]

    # ask and eval-answers: default stays classic, and "auto" is accepted
    assert main(["ask", "alpha", "--corpus", str(tmp_path), "--backend", "claude"],
                out=io.StringIO(), runner=runner) == 0
    assert seen[-1].startswith("Documentation fragments:")
    assert main(["ask", "alpha", "--corpus", str(tmp_path), "--backend", "ollama", "--model", "m",
                 "--prompt-style", "auto"], out=io.StringIO(), runner=runner) == 0
    assert seen[-1].startswith("Question: alpha\n")


def test_4_eval_answers_records_resolved_style(tmp_path, monkeypatch):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")

    class Set:
        main = [Question("q1", "alpha text", ())]
        holdout, unanswerable = [], []

    monkeypatch.setattr(cli, "load_eval_set", lambda d: Set)
    refusing = lambda prompt: ModelAnswer(f"{NO_ANSWER} {REFUSAL}", 0.0, 0.0)
    for backend, extra, expected in (("ollama", ["--model", "qwen2.5:7b"], "question-first"), ("claude", [], "classic")):
        result = tmp_path / f"{backend}.json"
        assert main(["eval-answers", "--corpus", str(tmp_path), "--prompt-style", "auto", "--backend", backend,
                     *extra, "--out", str(result)], out=io.StringIO(), runner=refusing) == 0
        assert json.loads(result.read_text(encoding="utf-8"))["prompt_style"] == expected
