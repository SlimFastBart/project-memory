import io
from contextlib import redirect_stdout

from fastapi.testclient import TestClient

from docsearch.ask import Reply
from docsearch.cli import main


def _serve(tmp_path, extra, runner=None):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    calls = []
    buf = io.StringIO()

    def boom(prompt):
        raise AssertionError("real runner must not be called")

    with redirect_stdout(buf):
        code = main(
            ["serve", "--corpus", str(tmp_path), "--trace", str(tmp_path / "t.jsonl"), *extra],
            runner=runner or boom,
            uvicorn_run=lambda app, **kw: calls.append(app),
        )
    return code, calls, buf.getvalue()


def test_serve_fake_runner_answers_with_citation(tmp_path):
    code, calls, printed = _serve(tmp_path, ["--runner", "fake"])
    assert code == 0
    assert "fake" in printed
    r = TestClient(calls[0]).post("/ask", json={"question": "alpha text"})
    assert r.status_code == 200
    assert "[1]" in r.json()["answer"]


def test_serve_default_runner_is_claude(tmp_path):
    code, calls, printed = _serve(tmp_path, [])
    assert code == 0 and "claude" in printed


def test_max_chars_invalid_is_usage_error(tmp_path, capsys):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    for bad in ("0", "-5", "abc"):
        for cmd in (["ask", "alpha"], ["serve"], ["eval-answers"]):
            code = main([*cmd, "--corpus", str(tmp_path), "--max-chars", bad],
                        uvicorn_run=lambda *a, **k: None)
            assert code == 2, (cmd, bad)
            assert "usage:" in capsys.readouterr().err


def test_max_chars_reaches_ask_serve_and_eval(tmp_path, monkeypatch):
    import docsearch.cli as cli

    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    seen = {}

    def fake_ask(question, index, runner, limit=5, max_chars=None):
        seen["ask"] = max_chars
        return Reply("a", [], 0.0, 0.0)

    monkeypatch.setattr(cli, "ask", fake_ask)
    assert main(["ask", "alpha", "--corpus", str(tmp_path), "--max-chars", "300"],
                out=io.StringIO()) == 0
    assert seen["ask"] == 300

    import docsearch.api as api

    real_create = api.create_app
    monkeypatch.setattr(api, "create_app",
                        lambda *a, **k: seen.update(app=k.get("max_chars")) or real_create(*a, **k))
    code, _, _ = _serve(tmp_path, ["--runner", "fake", "--max-chars", "300"])
    assert code == 0 and seen["app"] == 300

    class Set:
        main, holdout, unanswerable = [], [], []

    monkeypatch.setattr(cli, "load_eval_set", lambda d: Set)

    def fake_eval(questions, unanswerable, index, runner, repeats, max_chars=None, engine="plain"):
        seen["eval"] = max_chars
        raise SystemExit  # stop before reporting

    monkeypatch.setattr(cli, "evaluate_answers", fake_eval)
    try:
        main(["eval-answers", "--corpus", str(tmp_path), "--max-chars", "300"], out=io.StringIO())
    except SystemExit:
        pass
    assert seen["eval"] == 300


def test_engine_graph_reaches_ask_serve_and_eval_answers(tmp_path, monkeypatch):
    import docsearch.answers as answers
    import docsearch.api as api
    import docsearch.cli as cli
    from docsearch.evalset import Question

    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    seen = []

    def fake_graph(question, index, runner, limit=5, max_chars=None):
        seen.append(question)
        return Reply("graph answer", [], 0.0, 0.0, True)

    def plain_must_not_run(*a, **k):
        raise AssertionError("plain ask must not run with --engine graph")

    for module in (cli, api, answers):
        monkeypatch.setattr(module, "ask_graph", fake_graph)
        monkeypatch.setattr(module, "ask", plain_must_not_run)

    out = io.StringIO()
    assert main(["ask", "alpha", "--corpus", str(tmp_path), "--engine", "graph"], out=out) == 0
    assert "graph answer" in out.getvalue()

    code, calls, _ = _serve(tmp_path, ["--runner", "fake", "--engine", "graph"])
    assert code == 0
    r = TestClient(calls[0]).post("/ask", json={"question": "from serve"})
    assert r.json()["answer"] == "graph answer"

    class Set:
        main = [Question("q1", "from eval", ())]
        holdout, unanswerable = [], []

    monkeypatch.setattr(cli, "load_eval_set", lambda d: Set)
    assert main(["eval-answers", "--corpus", str(tmp_path), "--engine", "graph"],
                out=io.StringIO()) == 0
    assert seen == ["alpha", "from serve", "from eval"]


def test_engine_unknown_is_usage_error(tmp_path, capsys):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    for cmd in (["ask", "alpha"], ["serve"], ["eval-answers"]):
        code = main([*cmd, "--corpus", str(tmp_path), "--engine", "xyz"],
                    uvicorn_run=lambda *a, **k: None)
        assert code == 2, cmd
        assert "usage:" in capsys.readouterr().err


def test_serve_unknown_runner_is_usage_error(tmp_path, capsys):
    code, calls, _ = _serve(tmp_path, ["--runner", "nope"])
    assert code == 2
    assert calls == []
    assert "usage:" in capsys.readouterr().err
