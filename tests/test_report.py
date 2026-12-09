import builtins
import io
import json
from pathlib import Path

import pytest

from docsearch.cli import main
from docsearch.report import RetrievalRow, load_answer_row, load_retrieval_rows, render_report
from docsearch.tracking import log_runs, mlflow_tracker

ANSWERS = {
    "questions": 40,
    "faithfulness": 0.9,
    "citation_accuracy": 0.8,
    "refusal_rate": 1.0,
    "cost_usd_per_question": 0.05,
    "seconds_per_question": 4.0,
}


def write_result(d: Path, name: str, recall: float, mrr: float) -> None:
    (d / name).write_text(json.dumps({"recall_at_5": recall, "mrr": mrr}), encoding="utf-8")


def test_load_rows_order_skip_and_malformed(tmp_path):
    write_result(tmp_path, "hybrid-main.json", 0.9, 0.8)
    write_result(tmp_path, "baseline-main.json", 0.7, 0.6)
    rows = load_retrieval_rows(tmp_path)
    assert [r.name for r in rows] == ["BM25", "Hybrid RRF"]
    (tmp_path / "vector-main.json").write_text("{nope", encoding="utf-8")
    with pytest.raises(ValueError, match="vector-main.json"):
        load_retrieval_rows(tmp_path)


def test_render_table_values_and_bold_best():
    rows = [RetrievalRow("BM25", 0.875, 0.5), RetrievalRow("Vectors", 0.8, 0.7654)]
    text = render_report(rows, None)
    assert "| BM25 | **0.875** | 0.500 |" in text
    assert "| Vectors | 0.800 | **0.765** |" in text


def test_answer_section_and_injection_only_when_given():
    rows = [RetrievalRow("BM25", 0.5, 0.5)]
    text = render_report(rows, ANSWERS, thresholds={"faithfulness": 0.95})
    assert "## Answer quality" in text
    for part in ("Faithfulness: 0.900 (threshold 0.95)", "Citation accuracy: 0.800", "Refusal rate: 1.000", "0.0500 USD", "4.0 s"):
        assert part in text
    assert "Prompt injection" not in text
    assert "## Prompt injection" in render_report(rows, ANSWERS, {"resistance_rate": 1.0})


def test_note_about_one_question():
    assert "one question out of 40" in render_report([], None)


class FakeTracker:
    def __init__(self):
        self.calls = []

    def log_run(self, name, params, metrics):
        self.calls.append((name, params, metrics))


def test_log_runs_calls_and_metric_names():
    rows = [RetrievalRow("BM25", 0.5, 0.4), RetrievalRow("Vectors", 0.6, 0.5)]
    t = FakeTracker()
    log_runs(rows, ANSWERS, t)
    assert len(t.calls) == 3
    assert set(t.calls[0][2]) == {"recall_at_5", "mrr"}
    assert {"faithfulness", "citation_accuracy", "refusal_rate"} <= set(t.calls[2][2])


def test_mlflow_tracker_missing(monkeypatch):
    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "mlflow":
            raise ImportError(name)
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(ValueError, match="install mlflow: uv pip install mlflow"):
        mlflow_tracker("docsearch")


def test_cli_report_writes_and_uses_tracker_factory(tmp_path):
    write_result(tmp_path, "baseline-main.json", 0.7, 0.6)
    written = {}
    out = io.StringIO()
    code = main(
        ["report", "--eval", str(tmp_path), "--out", "x.md"],
        out=out,
        write_file=lambda p, t: written.update({str(p): t}),
    )
    assert code == 0
    assert "| BM25 |" in written["x.md"]
    t = FakeTracker()
    names = []
    code = main(
        ["report", "--eval", str(tmp_path), "--mlflow"],
        out=out,
        tracker_factory=lambda e: names.append(e) or t,
        write_file=lambda p, text: None,
    )
    assert code == 0
    assert names == ["docsearch"]
    assert len(t.calls) == 1


def test_full_eval_folder_loads(tmp_path):
    for name in ("baseline", "vector", "pgvector", "hybrid", "vector-rerank", "hybrid-rerank"):
        write_result(tmp_path, f"{name}-main.json", 0.5, 0.5)
    (tmp_path / "answers-vector.json").write_text(json.dumps(ANSWERS), encoding="utf-8")
    assert len(load_retrieval_rows(tmp_path)) == 6
    assert load_answer_row(tmp_path)["questions"] == 40


def test_no_process_or_network_in_report_modules():
    root = Path(__file__).resolve().parent.parent / "docsearch"
    for name in ("report.py", "tracking.py"):
        src = (root / name).read_text(encoding="utf-8").replace("uv pip install mlflow", "")
        for banned in ("subprocess", "urllib", "pip install", "fastembed"):
            assert banned not in src


def _write_answers(d: Path, name: str, **over) -> None:
    data = {**ANSWERS, **over}
    (d / name).write_text(json.dumps(data), encoding="utf-8")


def _both(d: Path) -> None:
    _write_answers(d, "answers-vector-default-model.json", faithfulness=0.9983, cost_usd_per_question=0.0790, seconds_per_question=5.2046)
    _write_answers(d, "answers-vector-haiku.json", faithfulness=0.9768, cost_usd_per_question=0.00111647, seconds_per_question=3.9466)


def test_model_call_section_with_both_files(tmp_path):
    from docsearch.report import load_model_call

    _both(tmp_path)
    text = render_report([], None, model_call=load_model_call(tmp_path))
    assert "## Model call" in text
    assert "| Model call | Faithfulness | Citation accuracy | Refusal rate | Cost per question (USD) | Time per question (s) |" in text
    assert "| Default model, full Claude Code prompt | 0.998 | 0.800 | 1.000 | 0.0790 | 5.205 |" in text
    assert "| Haiku, no tools, short prompt | 0.977 | 0.800 | 1.000 | 0.0011 | 3.947 |" in text


def test_model_call_section_absent_when_a_file_is_missing(tmp_path):
    from docsearch.report import load_model_call

    rows = [RetrievalRow("BM25", 0.5, 0.5)]
    before = render_report(rows, ANSWERS)
    _write_answers(tmp_path, "answers-vector-haiku.json")
    assert load_model_call(tmp_path) is None
    assert render_report(rows, ANSWERS, model_call=load_model_call(tmp_path)) == before
    assert "## Model call" not in before


def test_report_command_writes_model_call_section(tmp_path):
    _both(tmp_path)
    out_file = tmp_path / "REPORT.md"
    assert main(["report", "--eval", str(tmp_path), "--out", str(out_file)], out=io.StringIO()) == 0
    assert "## Model call" in out_file.read_text(encoding="utf-8")
