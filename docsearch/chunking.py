import re
from dataclasses import dataclass
from typing import Sequence

from docsearch.corpus import Document

_HEADING = re.compile(r"^(#{1,6}) (.*)$")
_FENCES = ("```", "~~~")


@dataclass(frozen=True)
class Chunk:
    id: str
    doc_path: str
    doc_title: str
    headings: tuple[str, ...]
    text: str


def _sections(text: str) -> list[tuple[tuple[str, ...], list[str]]]:
    """Cut text at headings (outside fences) into (heading chain, body lines)."""
    sections: list[tuple[tuple[str, ...], list[str]]] = []
    stack: list[tuple[int, str]] = []
    body: list[str] = []
    fence = None
    for line in text.splitlines():
        if fence is None and line.startswith(_FENCES):
            fence = line[:3]
        elif fence is not None and line.startswith(fence):
            fence = None
        elif fence is None:
            m = _HEADING.match(line)
            if m:
                sections.append((tuple(t for _, t in stack), body))
                level = len(m.group(1))
                while stack and stack[-1][0] >= level:
                    stack.pop()
                stack.append((level, m.group(2).strip()))
                body = []
                continue
        body.append(line)
    sections.append((tuple(t for _, t in stack), body))
    return sections


def _units(lines: list[str]) -> list[str]:
    """Blocks separated by blank lines; a fenced block never ends inside."""
    units: list[str] = []
    cur: list[str] = []
    fence = None
    for line in lines:
        if fence is None and line.startswith(_FENCES):
            fence = line[:3]
        elif fence is not None and line.startswith(fence):
            fence = None
        elif fence is None and not line.strip():
            if cur:
                units.append("\n".join(cur))
                cur = []
            continue
        cur.append(line)
    if cur:
        units.append("\n".join(cur))
    return units


def _pieces(body: str, lines: list[str], max_chars: int) -> list[str]:
    if len(body) <= max_chars:
        return [body]
    pieces: list[str] = []
    cur = ""
    for unit in _units(lines):
        if cur and len(cur) + 2 + len(unit) <= max_chars:
            cur += "\n\n" + unit
        else:
            if cur:
                pieces.append(cur)
            cur = unit
    if cur:
        pieces.append(cur)
    return pieces


def split_document(doc: Document, max_chars: int = 1200) -> list[Chunk]:
    chunks: list[Chunk] = []
    for headings, lines in _sections(doc.text):
        body = "\n".join(lines).strip()
        if not body:
            continue
        for piece in _pieces(body, lines, max_chars):
            chunks.append(
                Chunk(f"{doc.path}#{len(chunks)}", doc.path, doc.title, headings, piece)
            )
    return chunks


def chunk_corpus(docs: Sequence[Document], max_chars: int = 1200) -> list[Chunk]:
    return [c for doc in docs for c in split_document(doc, max_chars)]
