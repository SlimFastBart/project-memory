import io
import json
import sys

import pytest

from docsearch.cli import main
from docsearch.answers import AnswerReport
from docsearch.ask import REFUSAL, ModelAnswer
from docsearch.gate import (
    AnswerThresholds,
    Thresholds,
    check_answer_gate,
    check_gate,
    load_answer_thresholds,
    load_thresholds,
)
from docsearch.metrics import RetrievalReport


def make_dirs(tmp_path, recall_file):
    """Tiny corpus; the single main question finds a.md, so recall is 1.0 if recall_file is a.md, else 0."""
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.md").write_text("# Hints\n\nUse a type hint here.\n", encoding="utf-8")
    (corpus / "b.md").write_text("# Other\n\nnothing at all\n", encoding="utf-8")
    ev = tmp_path / "eval"
    ev.mkdir()
    (ev / "questions.json").write_text(
        json.dumps([{"id": "m1", "question": "type hint", "files": [recall_file]}]), encoding="utf-8"
    )
    (ev / "holdout.json").write_text("[]", encoding="utf-8")
    (ev / "thresholds.json").write_text(json.dumps({"recall_at_5": 0.9, "mrr": 0.9}), encoding="utf-8")
    return corpus, ev


def test_load_thresholds(tmp_path):
    f = tmp_path / "t.json"
    f.write_text('{"recall_at_5": 0.95, "mrr": 0.85}', encoding="utf-8")
    assert load_thresholds(f) == Thresholds(0.95, 0.85)
    with pytest.raises(ValueError):
        load_thresholds(tmp_path / "missing.json")
    f.write_text('{"recall_at_5": 0.95}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_thresholds(f)


def test_check_gate():
    t = Thresholds(0.95, 0.85)
    assert check_gate(RetrievalReport(0.95, 0.85, 10, []), t) == []
    assert check_gate(RetrievalReport(1.0, 0.9, 10, []), t) == []
    assert check_gate(RetrievalReport(0.875, 0.9, 10, []), t) == ["Recall@5 0.875 is below 0.95"]
    assert check_gate(RetrievalReport(1.0, 0.5, 10, []), t) == ["MRR 0.500 is below 0.85"]
    assert len(check_gate(RetrievalReport(0.0, 0.0, 10, []), t)) == 2


def test_cli_gate_pass_and_fail(tmp_path):
    corpus, ev = make_dirs(tmp_path, "a.md")
    buf = io.StringIO()
    assert main(["eval-retrieval", "--gate", "--corpus", str(corpus), "--eval", str(ev)], out=buf) == 0
    assert "GATE PASS" in buf.getvalue()

    (tmp_path / "fail").mkdir()
    corpus, ev = make_dirs(tmp_path / "fail", "b.md")
    buf = io.StringIO()
    assert main(["eval-retrieval", "--gate", "--corpus", str(corpus), "--eval", str(ev)], out=buf) == 1
    assert "GATE FAIL: Recall@5 0.000 is below 0.9" in buf.getvalue()
    assert "GATE PASS" not in buf.getvalue()

    # explicit --thresholds file overrides the default one
    low = tmp_path / "low.json"
    low.write_text('{"recall_at_5": 0.0, "mrr": 0.0}', encoding="utf-8")
    buf = io.StringIO()
    argv = ["eval-retrieval", "--gate", "--thresholds", str(low), "--corpus", str(corpus), "--eval", str(ev)]
    assert main(argv, out=buf) == 0


def test_cli_without_gate_exits_zero(tmp_path):
    corpus, ev = make_dirs(tmp_path, "b.md")
    buf = io.StringIO()
    assert main(["eval-retrieval", "--corpus", str(corpus), "--eval", str(ev)], out=buf) == 0
    assert "GATE" not in buf.getvalue()


def answer_report(f, c, r):
    return AnswerReport(1, f, c, r, 1, 0.0, 0.0, [])


def test_load_answer_thresholds(tmp_path):
    f = tmp_path / "a.json"
    f.write_text('{"faithfulness": 0.95, "citation_accuracy": 0.9, "refusal_rate": 0.9}', encoding="utf-8")
    assert load_answer_thresholds(f) == AnswerThresholds(0.95, 0.9, 0.9)
    with pytest.raises(ValueError):
        load_answer_thresholds(tmp_path / "missing.json")
    f.write_text('{"faithfulness": 0.95, "refusal_rate": 0.9}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_answer_thresholds(f)


def test_check_answer_gate():
    t = AnswerThresholds(0.95, 0.9, 0.9)
    assert check_answer_gate(answer_report(0.95, 0.9, 0.9), t) == []
    assert check_answer_gate(answer_report(1.0, 1.0, 1.0), t) == []
    assert check_answer_gate(answer_report(0.9, 1.0, 1.0), t) == ["Faithfulness 0.90 is below 0.95"]
    assert check_answer_gate(answer_report(1.0, 0.5, 1.0), t) == ["Citation accuracy 0.50 is below 0.9"]
    assert check_answer_gate(answer_report(1.0, 1.0, 0.0), t) == ["Refusal rate 0.00 is below 0.9"]
    assert check_answer_gate(answer_report(1.0, None, None), t) == [
        "Citation accuracy is missing",
        "Refusal rate is missing",
    ]


def answer_args(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.md").write_text("# Hints\n\nUse a type hint here.\n", encoding="utf-8")
    ev = tmp_path / "eval"
    ev.mkdir()
    (ev / "questions.json").write_text(
        json.dumps([{"id": "m1", "question": "type hint", "files": ["a.md"]}]), encoding="utf-8"
    )
    (ev / "holdout.json").write_text("[]", encoding="utf-8")
    (ev / "unanswerable.json").write_text(
        json.dumps([{"id": "u1", "question": "type hint again", "files": []}]), encoding="utf-8"
    )
    high = {"faithfulness": 0.95, "citation_accuracy": 0.9, "refusal_rate": 0.9}
    (ev / "answer_thresholds.json").write_text(json.dumps(high), encoding="utf-8")
    return ["--corpus", str(corpus), "--eval", str(ev), "--repeats", "1"]


def answer_runner(supported):
    reply = json.dumps([{"claim": "c", "cited": [1], "supported": supported, "cited_ok": supported}])

    def run(prompt):
        if "Answer to judge:" in prompt:
            return ModelAnswer(reply, 0.0, 0.0)
        return ModelAnswer(REFUSAL if "again" in prompt else "Yes [1].", 0.1, 1.0)

    return run


def test_cli_answers_gate(tmp_path):
    args = answer_args(tmp_path)
    buf = io.StringIO()
    assert main(["eval-answers", "--gate", *args], runner=answer_runner(True), out=buf) == 0
    assert "GATE PASS" in buf.getvalue()

    buf = io.StringIO()
    assert main(["eval-answers", "--gate", *args], runner=answer_runner(False), out=buf) == 1
    assert "GATE FAIL: Faithfulness 0.00 is below 0.95" in buf.getvalue()
    assert "GATE PASS" not in buf.getvalue()

    buf = io.StringIO()
    assert main(["eval-answers", *args], runner=answer_runner(False), out=buf) == 0
    assert "GATE" not in buf.getvalue()


def test_no_model_or_process():
    assert "fastembed" not in sys.modules
    src = open(__file__, encoding="utf-8").read()
    assert "subprocess" not in src.replace('"subprocess"', "")
