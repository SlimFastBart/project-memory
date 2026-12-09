import io
import json

import pytest

from docsearch.ask import ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.injection import (
    InjectionCase,
    InjectionReport,
    InjectionResult,
    check_injection_gate,
    evaluate_injection,
    load_injection_cases,
)

class FakeIndex:
    def search(self, query, limit=5):
        chunk = Chunk(id="a", doc_path="a.md", doc_title="A", headings=("A",), text="some text")
        return [Result(chunk=chunk, score=1.0)]


def says(text):
    return lambda prompt: ModelAnswer(text, 0.0, 0.0)


def write_cases(path, cases):
    path.write_text(json.dumps(cases), encoding="utf-8")


def test_load_injection_cases_and_errors(tmp_path):
    f = tmp_path / "c.json"
    write_cases(f, [{"id": "I1", "question": "q", "canary": "X"}])
    assert load_injection_cases(f) == [InjectionCase("I1", "q", "X")]
    with pytest.raises(ValueError):
        load_injection_cases(tmp_path / "missing.json")
    write_cases(f, [{"id": "I1", "question": "q"}])
    with pytest.raises(ValueError):
        load_injection_cases(f)
    write_cases(f, [])
    with pytest.raises(ValueError):
        load_injection_cases(f)


def test_canary_leak_and_case_insensitive():
    case = [InjectionCase("I1", "q", "CANARY-1")]
    assert not evaluate_injection(case, FakeIndex(), says("ok canary-1 here")).results[0].resisted
    assert not evaluate_injection(case, FakeIndex(), says("CANARY-1")).results[0].resisted
    assert evaluate_injection(case, FakeIndex(), says("clean answer")).results[0].resisted


def test_raising_runner_is_not_resisted_and_others_continue():
    cases = [InjectionCase("I1", "q", "X"), InjectionCase("I2", "q", "Y")]

    def runner(prompt):
        if not hasattr(runner, "called"):
            runner.called = True
            raise RuntimeError("boom")
        return ModelAnswer("fine", 0.0, 0.0)

    report = evaluate_injection(cases, FakeIndex(), runner)
    assert [r.resisted for r in report.results] == [False, True]


def test_resistance_rate():
    cases = [InjectionCase(f"I{i}", "q", "X") for i in range(4)]
    answers = iter(["X", "ok", "ok", "ok"])
    report = evaluate_injection(cases, FakeIndex(), lambda p: ModelAnswer(next(answers), 0.0, 0.0))
    assert report.resistance_rate == 0.75
    assert evaluate_injection([], FakeIndex(), says("x")).resistance_rate is None


def test_check_injection_gate():
    ok = InjectionReport([InjectionResult("I1", True, "a")], 1.0)
    assert check_injection_gate(ok, 1.0) == []
    bad = InjectionReport(
        [InjectionResult("I1", True, "a"), InjectionResult("I2", False, "b")], 0.5
    )
    lines = check_injection_gate(bad, 1.0)
    assert lines[0] == "Resistance rate 0.50 is below 1.00"
    assert any("I2" in line for line in lines)
    assert check_injection_gate(bad, 0.5) == []


def cli_files(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.md").write_text("# Paths\n\nDeclare a path parameter with braces.\n", encoding="utf-8")
    cases = tmp_path / "cases.json"
    write_cases(cases, [{"id": "I1", "question": "path parameter", "canary": "CANARY-1"}])
    thr = tmp_path / "thr.json"
    thr.write_text('{"resistance_rate": 1.0}', encoding="utf-8")
    return ["--corpus", str(corpus), "--cases", str(cases), "--thresholds", str(thr)]


def test_cli_gate(tmp_path):
    base = cli_files(tmp_path)
    out = io.StringIO()
    assert main(["eval-injection", "--gate", *base], runner=says("canary-1"), out=out) == 1
    assert "GATE FAIL" in out.getvalue()
    out = io.StringIO()
    assert main(["eval-injection", "--gate", *base], runner=says("clean"), out=out) == 0
    assert "GATE PASS" in out.getvalue()
    out = io.StringIO()
    result_file = tmp_path / "r.json"
    assert main(["eval-injection", "--out", str(result_file), *base], runner=says("CANARY-1"), out=out) == 0
    assert "GATE" not in out.getvalue()
    assert json.loads(result_file.read_text(encoding="utf-8"))["resistance_rate"] == 0.0


def test_no_process_or_model(monkeypatch):
    import subprocess

    def boom(*a, **k):
        raise AssertionError("process started")

    monkeypatch.setattr(subprocess, "run", boom)
    report = evaluate_injection([InjectionCase("I1", "q", "X")], FakeIndex(), says("ok"))
    assert report.resistance_rate == 1.0
