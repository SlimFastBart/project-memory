"""Task 004: an answer with no content is "no answer", not a faithfulness score of 0."""

import io
import json
import socket
import subprocess

import pytest

from docsearch import answers
from docsearch.ask import REFUSAL, ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.evalset import Question
from docsearch.judge import judge, parse_judge_output

EMPTY = "[2] [4]"


def verdict(*supported):
    return json.dumps([{"claim": "c", "cited": [1], "supported": s, "cited_ok": s} for s in supported])


class FakeRetriever:
    def search(self, query, limit):
        return [Result(Chunk("a#0", "a.md", "Hints", ("Hints",), "Use a type hint"), 1.0)]


def fake_runner(judge_replies):
    """Questions with "blank" get only citation markers, with "again" a refusal; judge calls are recorded."""
    replies = iter(judge_replies)

    def run(prompt):
        if "Answer to judge:" in prompt:
            run.judge_calls += 1
            return ModelAnswer(next(replies), 0.0, 0.0)
        if "blank" in prompt:
            return ModelAnswer(EMPTY, 0.0, 0.0)
        return ModelAnswer(REFUSAL if "again" in prompt else "Yes [1].", 0.0, 0.0)

    run.judge_calls = 0
    return run


def questions(*texts):
    return [Question(f"q{i}", text, ("a.md",)) for i, text in enumerate(texts)]


def eval_args(tmp_path, *texts):
    """Thresholds of 0 so that only unjudged or empty answers can fail the gate."""
    corpus = tmp_path / "corpus"
    corpus.mkdir(exist_ok=True)
    (corpus / "a.md").write_text("# Hints\n\nUse a type hint here.\n", encoding="utf-8")
    ev = tmp_path / "eval"
    ev.mkdir(exist_ok=True)
    qs = [{"id": f"m{i}", "question": text, "files": ["a.md"]} for i, text in enumerate(texts)]
    (ev / "questions.json").write_text(json.dumps(qs), encoding="utf-8")
    (ev / "unanswerable.json").write_text(
        json.dumps([{"id": "u1", "question": "type hint again", "files": []}]), encoding="utf-8"
    )
    low = {"faithfulness": 0.0, "citation_accuracy": 0.0, "refusal_rate": 0.0}
    (ev / "answer_thresholds.json").write_text(json.dumps(low), encoding="utf-8")
    return ["eval-answers", "--corpus", str(corpus), "--eval", str(ev), "--repeats", "1"]


def test_empty_answer_check():
    for text in ("[2] [4]", "[1]", "  [3]  ", ""):
        assert answers.is_empty_answer(text) is True, text
    for text in ("[1] Use the flag.", "Use a type hint [1], then run it [2]."):
        assert answers.is_empty_answer(text) is False, text


def test_empty_answers_are_counted_not_judged_and_left_out_of_the_mean():
    runner = fake_runner([verdict(True), verdict(True, False)])
    report = answers.evaluate_answers(questions("one", "two", "blank"), [], FakeRetriever(), runner, repeats=1)
    assert report.empty_answers == 1
    assert runner.judge_calls == 2
    assert report.faithfulness == pytest.approx(0.75)
    assert report.citation_accuracy == pytest.approx(0.75)


def test_empty_row_is_neither_unjudged_nor_a_refusal():
    report = answers.evaluate_answers(questions("blank"), [], FakeRetriever(), fake_runner([]), repeats=1)
    assert [(r.empty, r.refused, r.judged) for r in report.rows] == [(True, False, True)]
    assert report.unjudged == 0


def test_empty_list_from_the_judge_is_not_judged():
    result = judge("a", FakeRetriever().search("q", 5), lambda p: ModelAnswer("[]", 0.0, 0.0))
    assert result.judged is False
    report = answers.evaluate_answers(questions("one"), [], FakeRetriever(), fake_runner(["[]"]), repeats=1)
    assert report.unjudged == 1


def test_null_cited_means_no_citations():
    claims = parse_judge_output('[{"claim": "x", "cited": null, "supported": true, "cited_ok": false}]')
    assert [c.cited for c in claims] == [()]


def test_eval_answers_reports_empty_answers_and_gate_fails(tmp_path):
    out_file = tmp_path / "out.json"
    args = [*eval_args(tmp_path, "type hint", "blank type hint"), "--out", str(out_file)]
    buf = io.StringIO()
    assert main(args, runner=fake_runner([verdict(True)]), out=buf) == 0
    assert "Empty answers: 1\n" in buf.getvalue()
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["empty_answers"] == 1
    assert [r["empty"] for r in data["rows"]] == [False, True]

    buf = io.StringIO()
    assert main([*args, "--gate"], runner=fake_runner([verdict(True)]), out=buf) == 1
    assert "GATE FAIL: 1 empty answer(s)" in buf.getvalue()
    assert "GATE PASS" not in buf.getvalue()


class FakeTracker:
    def __init__(self):
        self.calls = []

    def log_run(self, name, params, metrics):
        self.calls.append((name, params, metrics))


OLD = {
    "questions": 10,
    "faithfulness": 0.9,
    "citation_accuracy": 0.8,
    "refusal_rate": 1.0,
    "cost_usd_per_question": 0.05,
    "seconds_per_question": 4.0,
}
NEW = {**OLD, "unjudged": 2, "empty_answers": 3, "judge_cost_usd_per_question": 0.0123}


def run_report(folder, files):
    folder.mkdir()
    for name, data in files.items():
        (folder / name).write_text(json.dumps(data), encoding="utf-8")
    written, tracker = [], FakeTracker()
    code = main(
        ["report", "--eval", str(folder), "--mlflow"],
        out=io.StringIO(),
        tracker_factory=lambda experiment: tracker,
        write_file=lambda path, text: written.append(text),
    )
    assert code == 0
    return written[0], tracker.calls


def test_report_and_tracking_show_new_fields_only_when_present(tmp_path):
    text, calls = run_report(tmp_path / "new", {"answers-vector.json": NEW})
    assert "- Unjudged: 2\n" in text
    assert "- Empty answers: 3\n" in text
    assert "- Judge cost per question: 0.0123 USD\n" in text
    metrics = calls[0][2]
    assert (metrics["unjudged"], metrics["empty_answers"], metrics["judge_cost_usd_per_question"]) == (2, 3, 0.0123)

    text, calls = run_report(tmp_path / "old", {"answers-vector.json": OLD})
    for label in ("Unjudged", "Empty answers", "Judge cost"):
        assert label not in text
    assert not {"unjudged", "empty_answers", "judge_cost_usd_per_question"} & set(calls[0][2])

    # the model call table compares two files, here one new and one old
    text, _ = run_report(
        tmp_path / "table",
        {"answers-vector-default-model.json": NEW, "answers-vector-haiku.json": OLD},
    )
    assert "| Time per question (s) | Unjudged | Empty answers | Judge cost per question (USD) |" in text
    assert "| 4.000 | 2 | 3 | 0.0123 |" in text
    assert "| 4.000 | n/a | n/a | n/a |" in text


def test_empty_answer_run_opens_no_connection_and_starts_no_process(tmp_path, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("no connection, server or model process in tests")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "bind", refuse)
    monkeypatch.setattr(subprocess, "Popen", refuse)
    buf = io.StringIO()
    args = eval_args(tmp_path, "blank type hint", "blank hint")
    assert main(args, runner=fake_runner([]), out=buf) == 0
    assert "Empty answers: 2\n" in buf.getvalue()
