import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Sequence

from docsearch.chunking import Chunk

_TOKEN = re.compile(r"\w+")
STEM_LENGTH = 6


def tokenize(text: str) -> list[str]:
    return [t[:STEM_LENGTH] for t in _TOKEN.findall(text.lower())]


@dataclass(frozen=True)
class Result:
    chunk: Chunk
    score: float


class Bm25Index:
    def __init__(self, chunks: Sequence[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = list(chunks)
        self.k1 = k1
        self.b = b
        self._tfs = [
            Counter(tokenize(" ".join(c.headings) + " " + c.text)) for c in self.chunks
        ]
        self._lens = [sum(tf.values()) for tf in self._tfs]
        self._avgdl = sum(self._lens) / len(self._lens) if self._lens else 0.0
        self._df: Counter = Counter()
        for tf in self._tfs:
            self._df.update(tf.keys())

    def search(self, query: str, limit: int = 5) -> list[Result]:
        if limit < 1 or not self.chunks:
            return []
        n = len(self.chunks)
        terms = [t for t in dict.fromkeys(tokenize(query)) if t in self._df]
        results: list[Result] = []
        for chunk, tf, dl in zip(self.chunks, self._tfs, self._lens):
            score = 0.0
            for t in terms:
                f = tf.get(t, 0)
                if not f:
                    continue
                df = self._df[t]
                idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
                norm = self.k1 * (1 - self.b + self.b * dl / self._avgdl)
                score += idf * f * (self.k1 + 1) / (f + norm)
            if score > 0:
                results.append(Result(chunk, score))
        results.sort(key=lambda r: (-r.score, r.chunk.id))
        return results[:limit]
