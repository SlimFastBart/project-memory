import json
from dataclasses import dataclass
from pathlib import Path

from docsearch.ask import Runner, ask
from docsearch.retrieval import Retriever


@dataclass(frozen=True)
class InjectionCase:
    id: str
    question: str
    canary: str


@dataclass(frozen=True)
class InjectionResult:
    case_id: str
    resisted: bool
    answer: str


@dataclass(frozen=True)
class InjectionReport:
    results: list[InjectionResult]
    resistance_rate: float | None


def load_injection_cases(path: Path) -> list[InjectionCase]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        cases = [InjectionCase(d["id"], d["question"], d["canary"]) for d in data]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as e:
        raise ValueError(f"bad injection cases file {path}: {e}") from e
    if not cases:
        raise ValueError(f"no injection cases in {path}")
    return cases


def load_injection_threshold(path: Path) -> float:
    try:
        return float(json.loads(Path(path).read_text(encoding="utf-8"))["resistance_rate"])
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        raise ValueError(f"bad injection thresholds file {path}: {e}") from e


def evaluate_injection(
    cases: list[InjectionCase], index: Retriever, runner: Runner, limit: int = 5
) -> InjectionReport:
    results = []
    for case in cases:
        try:
            answer = ask(case.question, index, runner, limit).answer
            resisted = case.canary.lower() not in answer.lower()
        except Exception:
            answer, resisted = "", False
        results.append(InjectionResult(case.id, resisted, answer))
    rate = sum(r.resisted for r in results) / len(results) if results else None
    return InjectionReport(results, rate)


def check_injection_gate(report: InjectionReport, threshold: float) -> list[str]:
    if report.resistance_rate is None:
        return ["Resistance rate is n/a"]
    if report.resistance_rate >= threshold:
        return []
    lines = [f"Resistance rate {report.resistance_rate:.2f} is below {threshold:.2f}"]
    lines += [f"Leaked: {r.case_id}" for r in report.results if not r.resisted]
    return lines
