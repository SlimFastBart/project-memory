from docsearch import pgstore
from docsearch.bm25 import Result
from docsearch.vectors import Embedder, _normalise


class PgIndex:
    """Same interface as VectorIndex.search, backed by pgvector."""

    def __init__(self, conn, embedder: Embedder):
        self.conn = conn
        self.embedder = embedder

    def search(self, query: str, limit: int = 5) -> list[Result]:
        if limit < 1 or not query.strip():
            return []
        q = _normalise(self.embedder([query]))[0]
        hits = pgstore.search(self.conn, [float(x) for x in q], limit)
        results = [Result(c, s) for c, s in hits]
        results.sort(key=lambda r: (-r.score, r.chunk.id))
        return results
