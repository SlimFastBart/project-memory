from typing import Protocol

from docsearch.bm25 import Result


class Retriever(Protocol):
    def search(self, query: str, limit: int) -> list[Result]: ...
