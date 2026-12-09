import io
import subprocess
from types import SimpleNamespace

import pytest

import docsearch.cli as cli
from docsearch.ask import CLAUDE_ISOLATION_ARGS, SYSTEM_PROMPT, ModelAnswer, Reply, make_runner, run_claude


def _capture(monkeypatch, stdout='{"result": "ok [1]", "total_cost_usd": 0.001, "duration_ms": 500}'):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    return seen


def test_run_claude_no_tools_short_system_prompt_no_model(monkeypatch):
    seen = _capture(monkeypatch)
    run_claude("q", model="default")
    cmd = seen["cmd"]
    assert cmd[cmd.index("--tools") + 1] == ""
    assert cmd[cmd.index("--system-prompt") + 1] == SYSTEM_PROMPT
    i = cmd.index(CLAUDE_ISOLATION_ARGS[0])
    assert cmd[i : i + len(CLAUDE_ISOLATION_ARGS)] == CLAUDE_ISOLATION_ARGS
    assert "--model" not in cmd


def test_run_claude_with_model(monkeypatch):
    seen = _capture(monkeypatch)
    run_claude("q", model="haiku")
    cmd = seen["cmd"]
    assert cmd[cmd.index("--model") + 1] == "haiku"


def test_make_runner_returns_model_answer(monkeypatch):
    seen = _capture(monkeypatch)
    answer = make_runner("haiku")("q")
    assert answer == ModelAnswer("ok [1]", 0.001, 0.5)
    assert "haiku" in seen["cmd"]


def test_system_prompt_is_short_and_mentions_citing():
    assert 0 < len(SYSTEM_PROMPT) < 400
    assert "[n]" in SYSTEM_PROMPT


def _fake_factory(monkeypatch):
    models = []

    def factory(model):
        models.append(model)
        return lambda prompt: ModelAnswer("x", 0.0, 0.0)

    monkeypatch.setattr(cli, "make_runner", factory)
    return models


def test_serve_and_ask_pass_model_to_runner(tmp_path, monkeypatch):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    monkeypatch.setattr(cli, "ask", lambda *a, **k: Reply("a", [], 0.0, 0.0))
    models = _fake_factory(monkeypatch)
    base_serve = ["serve", "--corpus", str(tmp_path), "--trace", str(tmp_path / "t.jsonl")]
    base_ask = ["ask", "alpha", "--corpus", str(tmp_path)]

    def run(cmd):
        assert cli.main(cmd, out=io.StringIO(), uvicorn_run=lambda *a, **k: None) == 0
        return models[-1]

    monkeypatch.delenv("DOCSEARCH_MODEL", raising=False)
    assert run([*base_serve, "--model", "haiku"]) == "haiku"
    assert run([*base_ask, "--model", "haiku"]) == "haiku"
    assert run(base_serve) == "haiku"
    assert run(base_ask) == "haiku"
    monkeypatch.setenv("DOCSEARCH_MODEL", "sonnet")
    assert run(base_serve) == "sonnet"
    assert run(base_ask) == "sonnet"
    assert run([*base_ask, "--model", "haiku"]) == "haiku"


def test_eval_answers_passes_model_to_runner(tmp_path, monkeypatch):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    models = _fake_factory(monkeypatch)

    class Set:
        main, holdout, unanswerable = [], [], []

    monkeypatch.setattr(cli, "load_eval_set", lambda d: Set)

    def stop(*a, **k):
        raise SystemExit

    monkeypatch.setattr(cli, "evaluate_answers", stop)
    with pytest.raises(SystemExit):
        cli.main(["eval-answers", "--corpus", str(tmp_path), "--model", "haiku"], out=io.StringIO())
    assert models == ["haiku"]


def test_build_prompt_unchanged():
    from docsearch.ask import build_prompt
    from docsearch.bm25 import Result
    from docsearch.chunking import Chunk

    r = Result(Chunk("a", "a.md", "T", ("H",), "body"), 1.0)
    prompt = build_prompt("why?", [r])
    assert prompt.startswith("Documentation fragments:\n\n[1] a.md | H\nbody\n\nQuestion: why?\n\nRules:\n")
    assert "After each sentence put the number of the fragment it comes from in square brackets, like [2]." in prompt


def test_no_real_process_is_started(monkeypatch):
    def fail(*a, **k):
        raise AssertionError("process started")

    monkeypatch.setattr(subprocess, "run", fail)
    assert cli.main(["ask"], out=io.StringIO()) == 2


def _model_flag(cmd):
    return cmd[cmd.index("--model") + 1] if "--model" in cmd else None


def _resolved(monkeypatch, argv, env=None):
    """Run a CLI command with a fake subprocess.run and return the claude command line."""
    seen = _capture(monkeypatch)
    monkeypatch.delenv("DOCSEARCH_MODEL", raising=False)
    if env is not None:
        monkeypatch.setenv("DOCSEARCH_MODEL", env)
    cli.main(argv, out=io.StringIO())
    return seen.get("cmd")


def _ask_argv(tmp_path, *extra):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    return ["ask", "alpha", "--corpus", str(tmp_path), *extra]


def test_cli_default_passes_model_haiku(tmp_path, monkeypatch):
    assert _model_flag(_resolved(monkeypatch, _ask_argv(tmp_path))) == "haiku"


def test_env_model_and_option_wins(tmp_path, monkeypatch):
    assert _model_flag(_resolved(monkeypatch, _ask_argv(tmp_path), env="sonnet")) == "sonnet"
    assert _model_flag(_resolved(monkeypatch, _ask_argv(tmp_path, "--model", "opus"), env="sonnet")) == "opus"


def test_default_value_passes_no_model_flag(tmp_path, monkeypatch):
    assert _model_flag(_resolved(monkeypatch, _ask_argv(tmp_path, "--model", "default"))) is None
    assert _model_flag(_resolved(monkeypatch, _ask_argv(tmp_path), env="default")) is None
    assert _model_flag(_resolved(monkeypatch, _ask_argv(tmp_path, "--model", "opus"), env="default")) == "opus"


def test_all_commands_use_same_model_resolution(tmp_path, monkeypatch):
    models = _fake_factory(monkeypatch)
    monkeypatch.setattr(cli, "ask", lambda *a, **k: Reply("a", [], 0.0, 0.0))
    monkeypatch.delenv("DOCSEARCH_MODEL", raising=False)
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")

    class Set:
        main, holdout, unanswerable = [], [], []

    monkeypatch.setattr(cli, "load_eval_set", lambda d: Set)
    monkeypatch.setattr(cli, "evaluate_answers", lambda *a, **k: (_ for _ in ()).throw(SystemExit))
    monkeypatch.setattr(cli, "eval_injection", lambda args, out, runner, embedder=None: 0)
    corpus = ["--corpus", str(tmp_path)]
    for env in (None, "sonnet"):
        if env:
            monkeypatch.setenv("DOCSEARCH_MODEL", env)
        want = env or "haiku"
        models.clear()
        cli.main(["ask", "alpha", *corpus], out=io.StringIO())
        cli.main(["serve", *corpus, "--trace", str(tmp_path / "t.jsonl")], out=io.StringIO(), uvicorn_run=lambda *a, **k: None)
        with pytest.raises(SystemExit):
            cli.main(["eval-answers", *corpus], out=io.StringIO())
        cli.main(["eval-injection", *corpus], out=io.StringIO())
        assert models == [want] * 4
        assert cli._default_model() == want
