import json
from dataclasses import dataclass
from pathlib import Path

from docsearch.answers import AnswerReport
from docsearch.metrics import RetrievalReport


@dataclass(frozen=True)
class Thresholds:
    recall_at_5: float
    mrr: float


def load_thresholds(path: Path) -> Thresholds:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return Thresholds(float(data["recall_at_5"]), float(data["mrr"]))
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as e:
        raise ValueError(f"bad thresholds file {path}: {e!r}") from e


def check_gate(report: RetrievalReport, thresholds: Thresholds) -> list[str]:
    failures = []
    if report.recall_at_5 < thresholds.recall_at_5:
        failures.append(f"Recall@5 {report.recall_at_5:.3f} is below {thresholds.recall_at_5}")
    if report.mrr < thresholds.mrr:
        failures.append(f"MRR {report.mrr:.3f} is below {thresholds.mrr}")
    return failures


@dataclass(frozen=True)
class AnswerThresholds:
    faithfulness: float
    citation_accuracy: float
    refusal_rate: float


def load_answer_thresholds(path: Path) -> AnswerThresholds:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return AnswerThresholds(
            float(data["faithfulness"]), float(data["citation_accuracy"]), float(data["refusal_rate"])
        )
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as e:
        raise ValueError(f"bad thresholds file {path}: {e!r}") from e


def check_answer_gate(report: AnswerReport, thresholds: AnswerThresholds) -> list[str]:
    failures = []
    for label, value, limit in (
        ("Faithfulness", report.faithfulness, thresholds.faithfulness),
        ("Citation accuracy", report.citation_accuracy, thresholds.citation_accuracy),
        ("Refusal rate", report.refusal_rate, thresholds.refusal_rate),
    ):
        if value is None:
            failures.append(f"{label} is missing")
        elif value < limit:
            failures.append(f"{label} {value:.2f} is below {limit}")
    return failures
