"""The owner-approved gate thresholds. Changing a number needs a decision entry (decision 009)."""

from pathlib import Path

from docsearch.answers import AnswerReport
from docsearch.gate import (
    AnswerThresholds,
    Thresholds,
    check_answer_gate,
    check_gate,
    load_answer_thresholds,
    load_thresholds,
)
from docsearch.metrics import RetrievalReport

EVAL = Path(__file__).resolve().parents[1] / "eval"


def answer_report(f, c, r):
    return AnswerReport(1, f, c, r, 1, 0.0, 0.0, [])


def test_retrieval_thresholds_are_frozen():
    assert load_thresholds(EVAL / "thresholds.json") == Thresholds(0.90, 0.0)


def test_claude_answer_thresholds_are_frozen():
    assert load_answer_thresholds(EVAL / "answer_thresholds.json") == AnswerThresholds(0.95, 0.90, 0.90)


def test_local_answer_thresholds_are_frozen():
    assert load_answer_thresholds(EVAL / "answer_thresholds_local.json") == AnswerThresholds(0.90, 0.0, 0.0)


def test_claude_profile_gate():
    t = load_answer_thresholds(EVAL / "answer_thresholds.json")
    assert check_answer_gate(answer_report(0.987, 0.979, 1.0), t) == []
    assert len(check_answer_gate(answer_report(0.94, 0.979, 1.0), t)) == 1
    assert len(check_answer_gate(answer_report(0.987, 0.89, 1.0), t)) == 1
    assert len(check_answer_gate(answer_report(0.987, 0.979, 0.89), t)) == 1


def test_local_profile_gate():
    t = load_answer_thresholds(EVAL / "answer_thresholds_local.json")
    assert check_answer_gate(answer_report(0.93, 0.74, 0.75), t) == []
    assert len(check_answer_gate(answer_report(0.89, 0.74, 0.75), t)) == 1


def test_retrieval_gate():
    t = load_thresholds(EVAL / "thresholds.json")
    assert check_gate(RetrievalReport(0.917, 0.0, 10, []), t) == []
    assert len(check_gate(RetrievalReport(0.89, 0.0, 10, []), t)) == 1
