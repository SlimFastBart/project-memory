import io
import json

import pytest

from docsearch.answers import evaluate_answers
from docsearch.ask import REFUSAL, ModelAnswer, ask
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.evalset import Question


class FakeRetriever:
    def __init__(self):
        self.chunk = Chunk("a#0", "a.md", "Hints", ("Hints",), "Use a type hint")

    def search(self, query, limit):
        return [Result(self.chunk, 1.0)]


class EmptyRetriever:
    def search(self, query, limit):
        return []


def judge_json(supported, cited, ok):
    return json.dumps([{"claim": "c", "cited": cited, "supported": supported, "cited_ok": ok}])


def fake_runner(answers, judge_replies, cost=0.1, seconds=2.0):
    """Answer prompts get the next answer; judge prompts the next judge reply."""
    a, j = iter(answers), iter(judge_replies)

    def run(prompt):
        if prompt.startswith("Documentation fragments:") and "Answer to judge:" in prompt:
            return ModelAnswer(next(j), 0.0, 0.0)
        return ModelAnswer(next(a), cost, seconds)

    return run


def test_score_claims_none_when_uncited():
    from docsearch.judge import Claim, score_claims

    assert score_claims([Claim("x", (), True, False)]) == (1.0, None)
    assert score_claims([Claim("x", (1,), True, True), Claim("y", (), True, False)]) == (1.0, 1.0)


def test_judge_none_when_no_run_cited():
    from docsearch.judge import judge

    uncited = judge_json(True, [], False)
    r = judge("a", FakeRetriever().search("q", 5), lambda p: ModelAnswer(uncited, 0, 0), 2)
    assert r.citation_accuracy is None
    mixed = iter([uncited, judge_json(True, [1], True)])
    r = judge("a", FakeRetriever().search("q", 5), lambda p: ModelAnswer(next(mixed), 0, 0), 2)
    assert r.citation_accuracy == 1.0


def test_ask_accepts_any_retriever():
    reply = ask("q", FakeRetriever(), lambda p: ModelAnswer("Yes [1].", 0.5, 1.0))
    assert reply.answer == "Yes [1]."
    assert [r.chunk.id for r in reply.sources] == ["a#0"]
    assert ask("q", EmptyRetriever(), lambda p: 1 / 0).answer == REFUSAL


def test_evaluate_answers_excludes_refusals_and_averages():
    qs = [Question("q1", "one", ("a.md",)), Question("q2", "two", ("a.md",)), Question("q3", "three", ("a.md",))]
    un = [Question("u1", "nope", ()), Question("u2", "nada", ())]
    runner = fake_runner(
        ["Good [1].", REFUSAL, "Ok [1].", REFUSAL, "Made up"],
        [judge_json(True, [1], True), judge_json(False, [1], False)],
    )
    report = evaluate_answers(qs, un, FakeRetriever(), runner, repeats=1)
    assert report.questions == 3
    assert [r.refused for r in report.rows] == [False, True, False]
    assert report.faithfulness == pytest.approx(0.5)
    assert report.citation_accuracy == pytest.approx(0.5)
    assert report.refusal_rate == pytest.approx(0.5)
    assert report.unanswerable_questions == 2
    assert report.cost_usd_per_question == pytest.approx(0.1)
    assert report.seconds_per_question == pytest.approx(2.0)


def test_evaluate_answers_counts_marked_refusal():
    un = [Question("u1", "nope", ())]
    qs = [Question("q1", "one", ("a.md",))]
    report = evaluate_answers(qs, un, FakeRetriever(), lambda p: ModelAnswer("NO_ANSWER: Nie wiem.", 0, 0), repeats=1)
    assert report.refusal_rate == 1.0
    assert [r.refused for r in report.rows] == [True]


def test_evaluate_answers_empty():
    report = evaluate_answers([], [], FakeRetriever(), lambda p: 1 / 0)
    assert (report.questions, report.faithfulness, report.citation_accuracy) == (0, 0.0, None)
    assert (report.refusal_rate, report.cost_usd_per_question, report.rows) == (None, 0.0, [])


def test_main_eval_answers(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.md").write_text("# Hints\n\nUse a type hint here.\n", encoding="utf-8")
    ev = tmp_path / "eval"
    ev.mkdir()
    qs = [{"id": f"m{i}", "question": "type hint", "files": ["a.md"]} for i in (1, 2)]
    (ev / "questions.json").write_text(json.dumps(qs), encoding="utf-8")
    (ev / "unanswerable.json").write_text(
        json.dumps([{"id": "u1", "question": "type hint again", "files": []}]), encoding="utf-8"
    )

    def runner(prompt):
        if "Answer to judge:" in prompt:
            return ModelAnswer(judge_json(True, [1], True), 0.0, 0.0)
        return ModelAnswer(REFUSAL if "again" in prompt else "Yes [1].", 0.2, 1.0)

    f = tmp_path / "out.json"
    buf = io.StringIO()
    argv = ["eval-answers", "--corpus", str(corpus), "--eval", str(ev), "--n", "1", "--repeats", "1", "--out", str(f)]
    assert main(argv, runner=runner, out=buf) == 0
    text = buf.getvalue()
    assert "Faithfulness: 1.000" in text
    assert "Citation accuracy: 1.000" in text
    assert "Refusal rate: 1.000" in text
    data = json.loads(f.read_text(encoding="utf-8"))
    assert data["questions"] == 1
    assert data["set"] == "main"
    assert main(["eval-answers", "--set", "nope", "--eval", str(ev)], runner=runner, out=io.StringIO()) == 2
