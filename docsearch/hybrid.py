from typing import Sequence

from docsearch.bm25 import Bm25Index, Result
from docsearch.vectors import VectorIndex


def rrf(rankings: Sequence[Sequence[Result]], k: int = 60, limit: int = 5) -> list[Result]:
    if limit < 1:
        return []
    scores: dict[str, float] = {}
    first: dict[str, Result] = {}
    for ranking in rankings:
        for rank, result in enumerate(ranking, start=1):
            cid = result.chunk.id
            first.setdefault(cid, result)
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
    fused = [Result(first[cid].chunk, score) for cid, score in scores.items()]
    fused.sort(key=lambda r: (-r.score, r.chunk.id))
    return fused[:limit]


class HybridIndex:
    def __init__(self, bm25: Bm25Index, vectors: VectorIndex, k: int = 60, pool: int = 20):
        self.bm25 = bm25
        self.vectors = vectors
        self.k = k
        self.pool = pool

    def search(self, query: str, limit: int = 5) -> list[Result]:
        lists = [
            self.bm25.search(query, self.pool)[: self.pool],
            self.vectors.search(query, self.pool)[: self.pool],
        ]
        return rrf(lists, self.k, limit)
