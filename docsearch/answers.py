import re
from dataclasses import dataclass
from typing import Sequence

from docsearch.ask import Runner, ask
from docsearch.evalset import Question
from docsearch.graph import ask_graph
from docsearch.judge import judge
from docsearch.refusal import refusal_rate
from docsearch.retrieval import Retriever


@dataclass(frozen=True)
class AnswerRow:
    id: str
    faithfulness: float
    citation_accuracy: float | None
    refused: bool
    cost_usd: float
    seconds: float
    judged: bool = True
    judge_cost_usd: float = 0.0
    empty: bool = False


@dataclass(frozen=True)
class AnswerReport:
    questions: int
    faithfulness: float
    citation_accuracy: float | None
    refusal_rate: float | None
    unanswerable_questions: int
    cost_usd_per_question: float
    seconds_per_question: float
    rows: list[AnswerRow]
    unjudged: int = 0
    judge_cost_usd_per_question: float = 0.0
    empty_answers: int = 0


def is_empty_answer(text: str) -> bool:
    """True when nothing but citation markers like [1] and whitespace is left."""
    return not re.sub(r"\[\d+\]", "", text).strip()


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def evaluate_answers(
    answerable: Sequence[Question],
    unanswerable: Sequence[Question],
    retriever: Retriever,
    runner: Runner,
    repeats: int = 3,
    max_chars: int | None = None,
    engine: str = "plain",
    judge_runner: Runner | None = None,
    prompt_style: str = "classic",
) -> AnswerReport:
    ask_fn = ask_graph if engine == "graph" else ask
    rows = []
    for q in answerable:
        style = {"prompt_style": prompt_style} if prompt_style != "classic" else {}
        reply = ask_fn(q.text, retriever, runner, max_chars=max_chars, **style)
        if reply.refused:
            # nothing to judge: a refusal has no claims
            row = AnswerRow(q.id, 0.0, None, True, reply.cost_usd, reply.seconds)
        elif is_empty_answer(reply.answer):
            row = AnswerRow(q.id, 0.0, None, False, reply.cost_usd, reply.seconds, empty=True)
        else:
            verdict = judge(reply.answer, retriever.search(q.text, 5), judge_runner or runner, repeats)
            row = AnswerRow(
                q.id,
                verdict.faithfulness,
                verdict.citation_accuracy,
                False,
                reply.cost_usd,
                reply.seconds,
                verdict.judged,
                verdict.cost_usd,
            )
        rows.append(row)

    rate = refusal_rate(unanswerable, retriever, runner)[0] if unanswerable else None
    scored = [r for r in rows if r.judged and not r.refused and not r.empty]
    faith = _mean([r.faithfulness for r in scored])
    cites = _mean([r.citation_accuracy for r in scored if r.citation_accuracy is not None])
    return AnswerReport(
        questions=len(rows),
        faithfulness=faith or 0.0,
        citation_accuracy=cites,
        refusal_rate=rate,
        unanswerable_questions=len(unanswerable),
        cost_usd_per_question=_mean([r.cost_usd for r in rows]) or 0.0,
        seconds_per_question=_mean([r.seconds for r in rows]) or 0.0,
        rows=rows,
        unjudged=sum(not r.judged for r in rows),
        judge_cost_usd_per_question=_mean([r.judge_cost_usd for r in rows]) or 0.0,
        empty_answers=sum(r.empty for r in rows),
    )
