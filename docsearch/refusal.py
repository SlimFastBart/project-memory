from typing import Sequence

from docsearch.ask import Runner, ask
from docsearch.bm25 import Bm25Index
from docsearch.evalset import Question


def refusal_rate(
    questions: Sequence[Question], index: Bm25Index, runner: Runner
) -> tuple[float, list[str]]:
    if not questions:
        return 0.0, []
    not_refused = [
        q.id for q in questions if not ask(q.text, index, runner).refused
    ]
    return (len(questions) - len(not_refused)) / len(questions), not_refused
