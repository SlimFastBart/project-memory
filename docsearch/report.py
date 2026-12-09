import json
from dataclasses import dataclass
from pathlib import Path

FILES = [
    ("baseline-main.json", "BM25"),
    ("vector-main.json", "Vectors"),
    ("pgvector-main.json", "pgvector"),
    ("hybrid-main.json", "Hybrid RRF"),
    ("vector-rerank-main.json", "Vectors + rerank"),
    ("hybrid-rerank-main.json", "Hybrid + rerank"),
]
ANSWER_KEYS = (
    "questions",
    "faithfulness",
    "citation_accuracy",
    "refusal_rate",
    "cost_usd_per_question",
    "seconds_per_question",
)
# absent from older result files; shown when present: (key, label, table label, format)
OPTIONAL_KEYS = (
    ("unjudged", "Unjudged", "Unjudged", "{}"),
    ("empty_answers", "Empty answers", "Empty answers", "{}"),
    ("judge_cost_usd_per_question", "Judge cost per question", "Judge cost per question (USD)", "{:.4f}"),
)


@dataclass(frozen=True)
class RetrievalRow:
    name: str
    recall_at_5: float
    mrr: float


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise ValueError(f"{path.name}: {e}") from e
    if not isinstance(data, dict):
        raise ValueError(f"{path.name}: expected a JSON object")
    return data


def _number(data: dict, key: str, path: Path):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{path.name}: missing or invalid '{key}'")
    return value


def load_retrieval_rows(eval_dir: Path) -> list[RetrievalRow]:
    rows = []
    for filename, name in FILES:
        path = Path(eval_dir) / filename
        if not path.exists():
            continue
        data = _read(path)
        rows.append(
            RetrievalRow(
                name, float(_number(data, "recall_at_5", path)), float(_number(data, "mrr", path))
            )
        )
    return rows


def _answer_values(path: Path) -> dict:
    data = _read(path)
    keys = [*ANSWER_KEYS, *(key for key, *_ in OPTIONAL_KEYS if key in data)]
    return {key: _number(data, key, path) for key in keys}


def load_answer_row(eval_dir: Path) -> dict | None:
    path = Path(eval_dir) / "answers-vector.json"
    if not path.exists():
        return None
    return _answer_values(path)


MODEL_CALL_FILES = (
    ("answers-vector-default-model.json", "Default model, full Claude Code prompt"),
    ("answers-vector-haiku.json", "Haiku, no tools, short prompt"),
)


def load_model_call(eval_dir: Path) -> list[tuple[str, dict]] | None:
    paths = [Path(eval_dir) / f for f, _ in MODEL_CALL_FILES]
    if not all(p.exists() for p in paths):
        return None
    return [(name, _answer_values(path)) for path, (_, name) in zip(paths, MODEL_CALL_FILES)]


def _bold_best(values: list[float]) -> list[str]:
    best = max(values, default=None)
    return [f"**{v:.3f}**" if v == best else f"{v:.3f}" for v in values]


def render_report(
    rows: list[RetrievalRow],
    answers: dict | None,
    injection: dict | None = None,
    thresholds: dict | None = None,
    model_call: list[tuple[str, dict]] | None = None,
) -> str:
    lines = ["# docsearch: before and after report", "", "## Retrieval", ""]
    lines += ["| Variant | Recall@5 | MRR |", "| --- | --- | --- |"]
    recalls = _bold_best([r.recall_at_5 for r in rows])
    mrrs = _bold_best([r.mrr for r in rows])
    for r, recall, mrr in zip(rows, recalls, mrrs):
        lines.append(f"| {r.name} | {recall} | {mrr} |")
    lines += ["", "## Answer quality", ""]
    if answers is None:
        lines.append("No answer results found.")
    else:
        t = thresholds or {}

        def limit(key: str) -> str:
            return f" (threshold {t[key]})" if key in t else ""

        lines += [
            f"- Questions: {answers['questions']}",
            f"- Faithfulness: {answers['faithfulness']:.3f}{limit('faithfulness')}",
            f"- Citation accuracy: {answers['citation_accuracy']:.3f}{limit('citation_accuracy')}",
            f"- Refusal rate: {answers['refusal_rate']:.3f}{limit('refusal_rate')}",
            f"- Cost per question: {answers['cost_usd_per_question']:.4f} USD",
            f"- Time per question: {answers['seconds_per_question']:.1f} s",
        ]
        for key, label, _, fmt in OPTIONAL_KEYS:
            if key in answers:
                unit = " USD" if key.endswith("per_question") else ""
                lines.append(f"- {label}: {fmt.format(answers[key])}{unit}")
    if injection is not None:
        rate = injection.get("resistance_rate")
        lines += [
            "",
            "## Prompt injection",
            "",
            f"- Resistance rate: {'n/a' if rate is None else f'{rate:.2f}'}",
        ]
    if model_call is not None:
        extra = [o for o in OPTIONAL_KEYS if any(o[0] in a for _, a in model_call)]
        lines += [
            "",
            "## Model call",
            "",
            "| Model call | Faithfulness | Citation accuracy | Refusal rate | Cost per question (USD) | Time per question (s) |"
            + "".join(f" {header} |" for _, _, header, _ in extra),
            "| --- | --- | --- | --- | --- | --- |" + " --- |" * len(extra),
        ]
        for name, a in model_call:
            lines.append(
                f"| {name} | {a['faithfulness']:.3f} | {a['citation_accuracy']:.3f} | {a['refusal_rate']:.3f} "
                f"| {a['cost_usd_per_question']:.4f} | {a['seconds_per_question']:.3f} |"
                + "".join(f" {fmt.format(a[key]) if key in a else 'n/a'} |" for key, _, _, fmt in extra)
            )
    lines += [
        "",
        "Note: a difference of one question out of 40 is not a conclusion.",
        "",
    ]
    return "\n".join(lines)
