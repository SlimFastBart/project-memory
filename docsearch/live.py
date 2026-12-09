"""An index that follows a corpus folder: only added and changed documents are embedded."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from docsearch.bm25 import Bm25Index, Result
from docsearch.chunking import Chunk, split_document
from docsearch.corpus import corpus_files, read_document
from docsearch.hybrid import HybridIndex
from docsearch.vectors import Embedder, VectorIndex, _normalise, chunk_text

_BATCH = 64


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest()


@dataclass
class SyncReport:
    added: list[str]
    changed: list[str]
    removed: list[str]
    embedded: int
    reused: int


class LiveIndex:
    def __init__(
        self,
        embedder: Embedder,
        model_name: str,
        state_dir: Path | None = None,
        prefix: str = "",
        max_chars: int = 1200,
    ):
        self.embedder = embedder
        self.model_name = model_name
        self.state_dir = None if state_dir is None else Path(state_dir)
        self.prefix = prefix
        self.max_chars = max_chars
        # document path -> {"hash", "chunks": [ids], "size", "mtime_ns"}; chunk id -> vector
        self._docs, self._rows = self._load_state()
        # document path -> its chunks from the last sync (memory only; lets sync skip unchanged files)
        self._parts: dict[str, list[Chunk]] = {}
        self._build([])

    def sync(self, root: Path, force: bool = False) -> SyncReport:
        docs: dict[str, dict] = {}
        chunks: list[Chunk] = []
        fresh: list[Chunk] = []
        added, changed = [], []
        root = Path(root)
        files = {self.prefix + f.relative_to(root).as_posix(): f for f in corpus_files(root)}
        parts_now: dict[str, list[Chunk]] = {}
        for path in sorted(files):
            file = files[path]
            stat = file.stat()  # before reading: a change during the read shows up next time
            old = self._docs.get(path)
            kept = self._parts.get(path)
            if (
                not force
                and old is not None
                and kept is not None
                and old.get("size") == stat.st_size
                and old.get("mtime_ns") == stat.st_mtime_ns
            ):
                docs[path] = old
                parts_now[path] = kept
                chunks.extend(kept)
                continue
            doc = read_document(root, file, self.prefix)
            if doc is None:
                continue
            parts = split_document(doc, self.max_chars)
            entry = {
                "hash": _digest(doc.text),
                "chunks": [c.id for c in parts],
                "size": stat.st_size,
                "mtime_ns": stat.st_mtime_ns,
            }
            docs[path] = entry
            parts_now[path] = parts
            chunks.extend(parts)
            if old is None:
                added.append(path)
            elif (old.get("hash"), old.get("chunks")) != (entry["hash"], entry["chunks"]):
                changed.append(path)
            else:
                continue
            fresh.extend(parts)
        self._parts = parts_now
        removed = sorted(set(self._docs) - set(docs))

        texts = [chunk_text(c) for c in fresh]
        vectors: list[list[float]] = []
        for i in range(0, len(texts), _BATCH):
            vectors.extend(self.embedder(texts[i : i + _BATCH]))
        new_rows = {c.id: row for c, row in zip(fresh, _normalise(vectors))}

        self._docs = docs
        self._rows = {c.id: new_rows[c.id] if c.id in new_rows else self._rows[c.id] for c in chunks}
        self._build(chunks)
        self._save_state()
        return SyncReport(added, changed, removed, len(fresh), len(chunks) - len(fresh))

    def contains(self, path: str) -> bool:
        return path in self._docs

    def search(self, query: str, limit: int = 5, retriever: str = "hybrid") -> list[Result]:
        return self._indexes[retriever].search(query, limit)

    def _build(self, chunks: list[Chunk]) -> None:
        self.chunks = chunks
        # built like VectorIndex.load: no document is embedded again
        vector = VectorIndex.__new__(VectorIndex)
        vector.chunks = list(chunks)
        vector.embedder = self.embedder
        vector.matrix = self._matrix([c.id for c in chunks])
        bm25 = Bm25Index(chunks)
        self._indexes = {"bm25": bm25, "vector": vector, "hybrid": HybridIndex(bm25, vector)}

    def _matrix(self, ids: list[str]) -> np.ndarray:
        if not ids:
            return np.empty((0, 0), dtype=np.float32)
        return np.stack([self._rows[i] for i in ids])

    def _load_state(self) -> tuple[dict, dict]:
        if self.state_dir is None:
            return {}, {}
        try:
            manifest = json.loads((self.state_dir / "manifest.json").read_text(encoding="utf-8"))
            with np.load(self.state_dir / "vectors.npz") as data:
                ids = [str(x) for x in data["ids"]]
                matrix = data["matrix"].astype(np.float32)
            docs = manifest["documents"]
            listed = [i for entry in docs.values() for i in entry["chunks"]]
            if (
                manifest["model_name"] != self.model_name
                or sorted(listed) != sorted(ids)
                or matrix.ndim != 2
                or len(matrix) != len(ids)
            ):
                return {}, {}
        except Exception:  # any missing or damaged state means a full rebuild
            return {}, {}
        return docs, dict(zip(ids, matrix))

    def _save_state(self) -> None:
        if self.state_dir is None:
            return
        self.state_dir.mkdir(parents=True, exist_ok=True)
        ids = [c.id for c in self.chunks]
        # vectors first: if the write stops in between, the old hashes force a new embedding
        with open(self.state_dir / "vectors.npz", "wb") as f:
            np.savez(f, ids=np.array(ids, dtype=str), matrix=self._matrix(ids))
        manifest = {"model_name": self.model_name, "documents": self._docs}
        (self.state_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
