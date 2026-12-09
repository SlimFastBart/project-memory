from typing import Callable, Sequence

from docsearch.bm25 import Result
from docsearch.vectors import chunk_text

Reranker = Callable[[str, Sequence[str]], list[float]]


def fastembed_reranker(model: str = "Xenova/ms-marco-MiniLM-L-6-v2") -> Reranker:
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    engine = TextCrossEncoder(model)

    def score(query: str, texts: Sequence[str]) -> list[float]:
        return [float(x) for x in engine.rerank(query, list(texts))]

    return score


def rerank(query: str, results: Sequence[Result], reranker: Reranker, limit: int = 5) -> list[Result]:
    if limit < 1 or not results:
        return []
    scores = reranker(query, [chunk_text(r.chunk) for r in results])
    out = [Result(r.chunk, float(s)) for r, s in zip(results, scores)]
    out.sort(key=lambda r: (-r.score, r.chunk.id))
    return out[:limit]


class RerankedIndex:
    def __init__(self, base, reranker: Reranker, pool: int = 20):
        self.base = base
        self.reranker = reranker
        self.pool = pool

    def search(self, query: str, limit: int = 5) -> list[Result]:
        return rerank(query, self.base.search(query, self.pool), self.reranker, limit)
