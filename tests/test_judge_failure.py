"""Task 003: a judge failure is "not judged", and the judge cost is counted."""

import io
import json
import socket
import subprocess

import pytest

from docsearch.answers import evaluate_answers
from docsearch.ask import REFUSAL, ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.evalset import Question
from docsearch.judge import judge

GARBAGE = "I cannot judge this."


def verdict(*supported):
    return json.dumps([{"claim": "c", "cited": [1], "supported": s, "cited_ok": s} for s in supported])


class FakeRetriever:
    def search(self, query, limit):
        return [Result(Chunk("a#0", "a.md", "Hints", ("Hints",), "Use a type hint"), 1.0)]


def fake_runner(judge_replies, judge_cost=0.0, answers=None):
    """Judge prompts get the next judge reply; question "again" is refused, others are answered."""
    replies = iter(judge_replies)

    def run(prompt):
        if "Answer to judge:" in prompt:
            return ModelAnswer(next(replies), judge_cost, 0.0)
        return ModelAnswer(REFUSAL if "again" in prompt else "Yes [1].", 0.1, 1.0)

    return run


def questions(*texts):
    return [Question(f"q{i}", text, ("a.md",)) for i, text in enumerate(texts)]


def eval_args(tmp_path):
    """Two answerable questions; thresholds of 0 so that only "not judged" can fail the gate."""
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
    low = {"faithfulness": 0.0, "citation_accuracy": 0.0, "refusal_rate": 0.0}
    (ev / "answer_thresholds.json").write_text(json.dumps(low), encoding="utf-8")
    return ["eval-answers", "--corpus", str(corpus), "--eval", str(ev), "--repeats", "1"]


def test_judge_marks_unparsable_runs_as_not_judged():
    results = FakeRetriever().search("q", 5)
    failed = judge("a", results, lambda p: ModelAnswer(GARBAGE, 0.0, 0.0))
    assert (failed.judged, failed.faithfulness, failed.citation_accuracy) == (False, 0.0, None)
    assert judge("a", results, lambda p: ModelAnswer(verdict(True), 0.0, 0.0)).judged is True


def test_judge_sums_cost_of_every_call():
    results = FakeRetriever().search("q", 5)
    replies = iter([ModelAnswer(GARBAGE, 0.01, 0.0), ModelAnswer(verdict(True), 0.02, 0.0), ModelAnswer(GARBAGE, 0.04, 0.0)])
    assert judge("a", results, lambda p: next(replies)).cost_usd == pytest.approx(0.07)
    assert judge("a", results, lambda p: ModelAnswer(GARBAGE, 0.01, 0.0)).cost_usd == pytest.approx(0.03)


def test_unjudged_rows_are_left_out_of_the_means():
    runner = fake_runner([verdict(True), verdict(True, False), GARBAGE])
    report = evaluate_answers(questions("one", "two", "three", "again"), [], FakeRetriever(), runner, repeats=1)
    assert report.unjudged == 1
    assert [r.judged for r in report.rows] == [True, True, False, True]  # a refusal needs no judge
    assert report.faithfulness == pytest.approx(0.75)
    assert report.citation_accuracy == pytest.approx(0.75)

    runner = fake_runner([GARBAGE, GARBAGE])
    report = evaluate_answers(questions("one", "two", "again"), [], FakeRetriever(), runner, repeats=1)
    assert report.unjudged == 2


def test_judge_cost_per_question_is_the_mean_over_answerable_questions():
    runner = fake_runner([verdict(True), GARBAGE, GARBAGE, GARBAGE], judge_cost=0.03)
    unanswerable = questions("nothing again")
    report = evaluate_answers(questions("one", "two", "again"), unanswerable, FakeRetriever(), runner, repeats=2)
    assert [r.judge_cost_usd for r in report.rows] == pytest.approx([0.06, 0.06, 0.0])
    assert report.judge_cost_usd_per_question == pytest.approx(0.04)
    assert report.cost_usd_per_question == pytest.approx(0.1)  # answering model only


def test_eval_answers_prints_and_writes_unjudged_and_judge_cost(tmp_path):
    out_file = tmp_path / "out.json"
    buf = io.StringIO()
    runner = fake_runner([verdict(True), GARBAGE], judge_cost=0.02)
    assert main([*eval_args(tmp_path), "--out", str(out_file)], runner=runner, out=buf) == 0
    assert "Unjudged: 1\n" in buf.getvalue()
    assert "Judge cost per question: 0.0200 USD\n" in buf.getvalue()
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["unjudged"] == 1
    assert data["judge_cost_usd_per_question"] == pytest.approx(0.02)


def test_gate_fails_when_a_question_was_not_judged(tmp_path):
    args = [*eval_args(tmp_path), "--gate"]
    buf = io.StringIO()
    assert main(args, runner=fake_runner([verdict(True), GARBAGE]), out=buf) == 1
    assert "GATE FAIL: 1 question(s) not judged" in buf.getvalue()
    assert "GATE PASS" not in buf.getvalue()

    buf = io.StringIO()
    assert main(args, runner=fake_runner([verdict(True), verdict(True)]), out=buf) == 0
    assert "GATE PASS" in buf.getvalue()
    assert "not judged" not in buf.getvalue()


def test_judge_failure_run_opens_no_connection_and_starts_no_process(tmp_path, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("no connection, server or model process in tests")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "bind", refuse)
    monkeypatch.setattr(subprocess, "Popen", refuse)
    buf = io.StringIO()
    assert main(eval_args(tmp_path), runner=fake_runner([GARBAGE, GARBAGE]), out=buf) == 0
    assert "Unjudged: 2\n" in buf.getvalue()
