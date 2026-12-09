import re
from collections.abc import Collection
from dataclasses import dataclass
from typing import Callable, Sequence

from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.evalset import Question

_PAGE = re.compile(r"Page (\d+)")


def _page(chunk: Chunk) -> int | None:
    for heading in reversed(chunk.headings):
        if m := _PAGE.fullmatch(heading):
            return int(m.group(1))
    return None


def recall_at_k(ranked_paths: Sequence[str], gold: Collection[str], k: int) -> float:
    if k < 1:
        return 0.0
    return 1.0 if any(p in gold for p in ranked_paths[:k]) else 0.0


def reciprocal_rank(
    ranked_paths: Sequence[str], gold: Collection[str], max_rank: int = 10
) -> float:
    for position, path in enumerate(ranked_paths[:max_rank], start=1):
        if path in gold:
            return 1 / position
    return 0.0


@dataclass(frozen=True)
class RetrievalReport:
    recall_at_5: float
    mrr: float
    questions: int
    misses: list[str]


def evaluate_retrieval(
    questions: Sequence[Question],
    search: Callable[[str, int], list[Result]],
) -> RetrievalReport:
    if not questions:
        return RetrievalReport(0.0, 0.0, 0, [])
    recall_sum = rr_sum = 0.0
    misses: list[str] = []
    for q in questions:
        # A result off the gold pages keeps its rank but matches no file.
        paths = [
            r.chunk.doc_path if not q.pages or _page(r.chunk) in q.pages else ""
            for r in search(q.text, 10)
        ]
        recall = recall_at_k(paths, q.files, 5)
        recall_sum += recall
        rr_sum += reciprocal_rank(paths, q.files, 10)
        if recall == 0.0:
            misses.append(q.id)
    n = len(questions)
    return RetrievalReport(recall_sum / n, rr_sum / n, n, misses)
