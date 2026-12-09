import io
import json
import urllib.error

import pytest

import docsearch.cli as cli
import docsearch.ollama as ollama
from docsearch.ask import ModelAnswer, Reply
from docsearch.evalset import Question


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake_urlopen(monkeypatch, payload=None, error=None):
    seen = {}

    def urlopen(request, timeout=None):
        seen["url"] = request.full_url
        seen["body"] = json.loads(request.data.decode("utf-8"))
        if error:
            raise error
        return FakeResponse(payload)

    monkeypatch.setattr(ollama.urllib.request, "urlopen", urlopen)
    return seen


def test_runner_posts_generate_request_and_returns_response(monkeypatch):
    monkeypatch.delenv("OLLAMA_HOST", raising=False)
    seen = _fake_urlopen(monkeypatch, {"response": "hello [1]"})
    answer = ollama.ollama_runner("qwen2.5:7b")("q")
    assert seen["url"] == "http://localhost:11434/api/generate"
    assert seen["body"] == {
        "model": "qwen2.5:7b", "prompt": "q", "stream": False, "options": {"temperature": 0},
    }
    assert answer.text == "hello [1]" and answer.cost_usd == 0.0


def test_seconds_from_total_duration(monkeypatch):
    _fake_urlopen(monkeypatch, {"response": "x", "total_duration": 2_500_000_000})
    assert ollama.ollama_runner("m")("q").seconds == 2.5


def test_host_from_environment_and_argument(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "myhost:11434")
    seen = _fake_urlopen(monkeypatch, {"response": "x"})
    ollama.ollama_runner("m")("q")
    assert seen["url"] == "http://myhost:11434/api/generate"
    ollama.ollama_runner("m", host="https://other:1")("q")
    assert seen["url"] == "https://other:1/api/generate"


def test_connection_error_names_host_and_model(monkeypatch):
    monkeypatch.delenv("OLLAMA_HOST", raising=False)
    _fake_urlopen(monkeypatch, error=urllib.error.URLError("refused"))
    with pytest.raises(RuntimeError) as e:
        ollama.ollama_runner("qwen2.5:7b", host="box:1")("q")
    assert "http://box:1" in str(e.value) and "qwen2.5:7b" in str(e.value)
    _fake_urlopen(monkeypatch, {"error": "model not found"})
    with pytest.raises(RuntimeError) as e:
        ollama.ollama_runner("qwen2.5:7b", host="box:1")("q")
    assert "http://box:1" in str(e.value) and "qwen2.5:7b" in str(e.value)


def test_backend_ollama_on_ask_and_serve(tmp_path, monkeypatch, capsys):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    monkeypatch.delenv("DOCSEARCH_MODEL", raising=False)
    monkeypatch.delenv("DOCSEARCH_BACKEND", raising=False)
    built = []
    monkeypatch.setattr(cli, "ollama_runner", lambda model: built.append(model) or (lambda p: ModelAnswer("x", 0.0, 0.0)))
    monkeypatch.setattr(cli, "make_runner", lambda m: (_ for _ in ()).throw(AssertionError("claude used")))
    monkeypatch.setattr(cli, "ask", lambda *a, **k: Reply("a", [], 0.0, 0.0))
    corpus = ["--corpus", str(tmp_path)]
    serve = ["serve", *corpus, "--trace", str(tmp_path / "t.jsonl")]
    noop = lambda *a, **k: None

    assert cli.main(["ask", "alpha", *corpus, "--backend", "ollama", "--model", "qwen2.5:7b"], out=io.StringIO()) == 0
    assert cli.main([*serve, "--backend", "ollama", "--model", "qwen2.5:7b"], out=io.StringIO(), uvicorn_run=noop) == 0
    assert built == ["qwen2.5:7b", "qwen2.5:7b"]

    # no model: one-line error and a non-zero code
    assert cli.main(["ask", "alpha", *corpus, "--backend", "ollama"], out=io.StringIO()) != 0
    assert cli.main([*serve, "--backend", "ollama"], out=io.StringIO(), uvicorn_run=noop) != 0
    err = capsys.readouterr().err.strip().splitlines()
    assert len(err) == 2 and all("model" in line for line in err)

    # the environment works the same
    monkeypatch.setenv("DOCSEARCH_BACKEND", "ollama")
    assert cli.main(["ask", "alpha", *corpus], out=io.StringIO()) != 0
    monkeypatch.setenv("DOCSEARCH_MODEL", "m1")
    assert cli.main(["ask", "alpha", *corpus], out=io.StringIO()) == 0
    assert built[-1] == "m1"


def _eval_setup(tmp_path, monkeypatch):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    monkeypatch.delenv("DOCSEARCH_MODEL", raising=False)
    monkeypatch.delenv("DOCSEARCH_BACKEND", raising=False)

    class Set:
        main = [Question("q1", "alpha", ())]
        holdout, unanswerable = [], []

    monkeypatch.setattr(cli, "load_eval_set", lambda d: Set)


def test_eval_answers_builds_separate_judge_runner(tmp_path, monkeypatch):
    import docsearch.answers as answers
    from docsearch.judge import JudgeResult

    _eval_setup(tmp_path, monkeypatch)
    answer_runner = lambda p: ModelAnswer("alpha [1]", 0.0, 0.0)
    judge_runner = lambda p: ModelAnswer("{}", 0.0, 0.0)
    monkeypatch.setattr(cli, "ollama_runner", lambda model: answer_runner)
    monkeypatch.setattr(cli, "make_runner", lambda model: judge_runner)
    judged = []

    def fake_judge(answer, results, runner, repeats=3):
        judged.append(runner)
        return JudgeResult(1.0, 1.0, 1)

    monkeypatch.setattr(answers, "judge", fake_judge)
    argv = ["eval-answers", "--corpus", str(tmp_path), "--backend", "ollama", "--model", "qwen2.5:7b",
            "--judge-backend", "claude", "--judge-model", "haiku"]
    assert cli.main(argv, out=io.StringIO()) == 0
    assert judged and all(r is judge_runner for r in judged)


def test_eval_answers_without_judge_options_uses_answer_runner(tmp_path, monkeypatch):
    import docsearch.answers as answers
    from docsearch.judge import JudgeResult

    _eval_setup(tmp_path, monkeypatch)
    answer_runner = lambda p: ModelAnswer("alpha [1]", 0.0, 0.0)
    monkeypatch.setattr(cli, "make_runner", lambda model: answer_runner)
    judged = []
    monkeypatch.setattr(answers, "judge", lambda a, r, runner, repeats=3: judged.append(runner) or JudgeResult(1.0, 1.0, 1))
    assert cli.main(["eval-answers", "--corpus", str(tmp_path)], out=io.StringIO()) == 0
    assert judged and all(r is answer_runner for r in judged)


def test_eval_answers_json_has_answer_and_judge_model(tmp_path, monkeypatch):
    import docsearch.answers as answers
    from docsearch.judge import JudgeResult

    _eval_setup(tmp_path, monkeypatch)
    monkeypatch.setattr(cli, "make_runner", lambda model: (lambda p: ModelAnswer("alpha [1]", 0.0, 0.0)))
    monkeypatch.setattr(cli, "ollama_runner", lambda model: (lambda p: ModelAnswer("alpha [1]", 0.0, 0.0)))
    monkeypatch.setattr(answers, "judge", lambda a, r, runner, repeats=3: JudgeResult(1.0, 1.0, 1))
    out = tmp_path / "r.json"
    base = ["eval-answers", "--corpus", str(tmp_path), "--out", str(out)]

    assert cli.main([*base, "--model", "default"], out=io.StringIO()) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["answer_model"] == "default" and data["judge_model"] == "default"

    assert cli.main([*base, "--backend", "ollama", "--model", "qwen2.5:7b", "--judge-model", "haiku"],
                    out=io.StringIO()) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["answer_model"] == "qwen2.5:7b" and data["judge_model"] == "haiku"


def test_evaluate_answers_uses_judge_runner_only_for_judging(monkeypatch):
    import docsearch.answers as answers
    from docsearch.bm25 import Bm25Index
    from docsearch.chunking import Chunk
    from docsearch.judge import JudgeResult

    index = Bm25Index([Chunk("a", "a.md", "T", ("H",), "alpha text")])
    asked, judged = [], []

    def answer_runner(prompt):
        asked.append(prompt)
        return ModelAnswer("alpha [1]", 0.0, 0.0)

    def judge_runner(prompt):
        raise AssertionError("judge runner must not write answers")

    monkeypatch.setattr(answers, "judge", lambda a, r, runner, repeats=3: judged.append(runner) or JudgeResult(1.0, 1.0, 1))
    answers.evaluate_answers([Question("q1", "alpha", ())], [], index, answer_runner, judge_runner=judge_runner)
    assert asked and judged == [judge_runner]


def test_no_real_connection_is_opened(monkeypatch):
    def fail(*a, **k):
        raise AssertionError("real connection")

    monkeypatch.setattr(ollama.urllib.request, "urlopen", fail)
    with pytest.raises(AssertionError):
        ollama.ollama_runner("m")("q")
