import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

from docsearch.bm25 import Result
from docsearch.chunking import Chunk

Embedder = Callable[[Sequence[str]], list[list[float]]]


DEFAULT_EMBED_MODEL = "BAAI/bge-small-en-v1.5"


def fastembed_embedder(model: str = DEFAULT_EMBED_MODEL) -> Embedder:
    from fastembed import TextEmbedding

    engine = TextEmbedding(model)

    def embed(texts: Sequence[str]) -> list[list[float]]:
        return [[float(x) for x in v] for v in engine.embed(list(texts))]

    embed.model_name = model
    return embed


def chunk_text(chunk: Chunk) -> str:
    if not chunk.headings:
        return chunk.text
    return " > ".join(chunk.headings) + "\n" + chunk.text


def _normalise(rows: Sequence[Sequence[float]], dim: int | None = None) -> np.ndarray:
    m = np.asarray(rows, dtype=np.float32)
    if m.size == 0:
        return m.reshape(0, dim or 0)
    norms = np.linalg.norm(m, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return m / norms


class VectorIndex:
    def __init__(self, chunks: Sequence[Chunk], embedder: Embedder, batch_size: int = 64):
        self.chunks = list(chunks)
        self.embedder = embedder
        rows: list[list[float]] = []
        step = max(1, batch_size)
        texts = [chunk_text(c) for c in self.chunks]
        for i in range(0, len(texts), step):
            rows.extend(embedder(texts[i : i + step]))
        self.matrix = _normalise(rows)

    def search(self, query: str, limit: int = 5) -> list[Result]:
        if limit < 1 or not self.chunks or not query.strip():
            return []
        q = _normalise(self.embedder([query]))[0]
        scores = self.matrix @ q
        results = [Result(c, float(s)) for c, s in zip(self.chunks, scores)]
        results.sort(key=lambda r: (-r.score, r.chunk.id))
        return results[:limit]

    def save(self, path: Path, model_name: str | None = None) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        ids = np.array([c.id for c in self.chunks], dtype=str)
        extra = {} if model_name is None else {"model": np.array(model_name, dtype=str)}
        with open(path, "wb") as f:
            np.savez(f, ids=ids, matrix=self.matrix, **extra)

    @classmethod
    def load_or_build(
        cls, path: Path, chunks: Sequence[Chunk], embedder: Embedder, model_name: str
    ) -> "VectorIndex":
        """Use the cache at path when it was built with model_name, else rebuild and overwrite it."""
        path = Path(path)
        if path.exists():
            try:
                with np.load(path) as data:
                    stored = str(data["model"]) if "model" in data.files else None
            except Exception:  # unreadable cache: rebuilt quietly, as before
                stored = model_name
            if stored != model_name:
                print(
                    f"docsearch: vector cache {path} was built with {stored or 'unknown'}, "
                    f"rebuilding for {model_name}",
                    file=sys.stderr,
                )
            else:
                try:
                    return cls.load(path, chunks, embedder)
                except ValueError:
                    pass
        index = cls(chunks, embedder)
        index.save(path, model_name)
        return index

    @classmethod
    def load(cls, path: Path, chunks: Sequence[Chunk], embedder: Embedder) -> "VectorIndex":
        with np.load(Path(path)) as data:
            ids = [str(x) for x in data["ids"]]
            matrix = data["matrix"]
        if ids != [c.id for c in chunks]:
            raise ValueError("stored ids differ from the ids of the fragments")
        index = cls.__new__(cls)
        index.chunks = list(chunks)
        index.embedder = embedder
        index.matrix = matrix.astype(np.float32)
        return index
