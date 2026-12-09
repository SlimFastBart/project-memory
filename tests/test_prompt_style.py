import io
import json

import pytest
from fastapi.testclient import TestClient

from docsearch.api import create_app
from docsearch.ask import NO_ANSWER, REFUSAL, ModelAnswer, ask, build_prompt
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.evalset import Question

QUESTION = "What is alpha?"

# Output of the classic build_prompt for _results(), written before the change.
GOLDEN_CLASSIC = (
    "Documentation fragments:\n"
    "\n"
    "[1] d.md | Intro > Types\n"
    "alpha text\n"
    "\n"
    "[2] e.md | Other\n"
    "beta text\n"
    "\n"
    "Question: What is alpha?\n"
    "\n"
    "Rules:\n"
    "- Answer only from the fragments above.\n"
    "- When the fragments do contain the answer, write the answer as full sentences in your own words. "
    "After each sentence put the number of the fragment it comes from in square brackets, like [2]. "
    "Never reply with only numbers.\n"
    "- If the fragments do not contain the answer, reply with NO_ANSWER: followed by the sentence "
    '"I don\'t know based on the documentation." written in the language of the question, and nothing else.\n'
    "- Answer in the language of the question."
)


def _results(long_text=None):
    a = Chunk("d.md#0", "d.md", "T", ("Intro", "Types"), long_text or "alpha text")
    b = Chunk("e.md#0", "e.md", "U", ("Other",), "beta text")
    return [Result(a, 2.0), Result(b, 1.0)]


class Index:
    def search(self, query, limit):
        return _results()


def _recorder():
    seen = []

    def runner(prompt):
        seen.append(prompt)
        return ModelAnswer("Alpha is text [1].", 0.0, 0.0)

    return seen, runner


def test_1_classic_default_equals_golden():
    assert build_prompt(QUESTION, _results()) == GOLDEN_CLASSIC
    assert build_prompt(QUESTION, _results(), style="classic") == GOLDEN_CLASSIC


def test_2_question_first_layout():
    p = build_prompt(QUESTION, _results(), style="question-first")
    assert p.startswith("Question: What is alpha?\n\nDocumentation fragments (")
    assert "fragment 1 is the best match" in p
    assert "Copy the number from the line that starts the fragment you used" in p
    assert p.endswith("Question again: What is alpha?")
    assert f"reply with {NO_ANSWER} followed by the sentence" in p and REFUSAL in p
    assert "- Answer in the language of the question." in p
    assert "[1] d.md | Intro > Types\nalpha text\n\n[2] e.md | Other\nbeta text\n\nRules:\n" in p


def test_3_unknown_style_and_max_chars():
    with pytest.raises(ValueError):
        build_prompt(QUESTION, _results(), style="nope")
    long_text = "word " * 100
    for style in ("classic", "question-first"):
        p = build_prompt(QUESTION, _results(long_text), max_chars=20, style=style)
        assert "word word word word ..." in p
        assert long_text.strip() not in p


def test_4_ask_passes_style_to_runner():
    seen, runner = _recorder()
    ask(QUESTION, Index(), runner, prompt_style="question-first")
    ask(QUESTION, Index(), runner)
    assert seen[0] == build_prompt(QUESTION, _results(), style="question-first")
    assert seen[1] == GOLDEN_CLASSIC


def test_5_cli_option(tmp_path, capsys):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    seen, runner = _recorder()
    out = io.StringIO()
    assert main(["ask", "alpha", "--corpus", str(tmp_path), "--prompt-style", "question-first"],
                out=out, runner=runner) == 0
    assert seen[0].startswith("Question: alpha\n")

    calls = []
    assert main(["serve", "--corpus", str(tmp_path), "--trace", str(tmp_path / "t.jsonl"),
                 "--prompt-style", "question-first"],
                runner=runner, uvicorn_run=lambda app, **kw: calls.append(app)) == 0
    TestClient(calls[0]).post("/ask", json={"question": "alpha text"})
    assert seen[1].endswith("Question again: alpha text")

    class Set:
        main = [Question("q1", "alpha text", ())]
        holdout, unanswerable = [], []

    import docsearch.cli as cli

    real = cli.load_eval_set
    cli.load_eval_set = lambda d: Set
    try:
        refusing = lambda prompt: (seen.append(prompt), ModelAnswer(f"{NO_ANSWER} {REFUSAL}", 0.0, 0.0))[1]
        result = tmp_path / "res.json"
        assert main(["eval-answers", "--corpus", str(tmp_path), "--prompt-style", "question-first",
                     "--out", str(result)], out=io.StringIO(), runner=refusing) == 0
        assert seen[2].endswith("Question again: alpha text")
        assert json.loads(result.read_text(encoding="utf-8"))["prompt_style"] == "question-first"
        default = tmp_path / "def.json"
        assert main(["eval-answers", "--corpus", str(tmp_path), "--out", str(default)],
                    out=io.StringIO(), runner=refusing) == 0
        assert json.loads(default.read_text(encoding="utf-8"))["prompt_style"] == "classic"
    finally:
        cli.load_eval_set = real

    for cmd in (["ask", "alpha"], ["serve"], ["eval-answers"]):
        code = main([*cmd, "--corpus", str(tmp_path), "--prompt-style", "xyz"],
                    uvicorn_run=lambda *a, **k: None)
        assert code == 2, cmd
        assert "usage:" in capsys.readouterr().err


def test_6_create_app_prompt_style():
    seen, runner = _recorder()
    client = TestClient(create_app(Index(), runner, prompt_style="question-first"))
    assert client.post("/ask", json={"question": QUESTION}).status_code == 200
    assert seen[0] == build_prompt(QUESTION, _results(), style="question-first")
    seen2, runner2 = _recorder()
    TestClient(create_app(Index(), runner2)).post("/ask", json={"question": QUESTION})
    assert seen2[0] == GOLDEN_CLASSIC
