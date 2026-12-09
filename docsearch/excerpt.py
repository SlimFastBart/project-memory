"""Pick the part of a fragment that is closest to the query (a display aid only)."""
import re

from docsearch.bm25 import tokenize

_BREAK = re.compile(r"(?<=[.?!])[ \t]+|(?<=\.)\n|\n[ \t]*\n")
_NUMBERED = re.compile(r"\d+\.")
_WORD = re.compile(r"\w+")

STOPWORDS = frozenset("""
a an the of to in on at for from by with and or but is are was were be been do does did
i you he she it we they my your what which who whom when where why how there that this
these those can could may might must should would will shall not no if as than then so
such any all some more most up out into about over under after before
w we z ze na od po za o u że się nie jest są był była ten ta te co jak kto który która
które czy lub albo oraz ale przez dla przy pod nad bez jeśli jeżeli gdy
""".split())


def _split_sentences(text: str, max_chars: int) -> list[tuple[int, int]]:
    """(start, end) spans covering the text; whitespace after a terminator stays with its sentence."""
    spans = []
    start = 0
    for m in _BREAK.finditer(text):
        before = text[start:m.start()]
        if text[m.start() - 1] == "." and "\n\n" not in m.group(0):
            if _NUMBERED.fullmatch(before.strip()):
                continue  # "3. " opens a numbered item
            if text[:m.start()].lower().endswith(("e.g.", "i.e.")):
                continue
        spans.append((start, m.end()))
        start = m.end()
    if start < len(text):
        spans.append((start, len(text)))
    out = []
    for s, e in spans:
        while e - s > max_chars:
            cut = text.rfind(" ", s, s + max_chars)
            if cut <= s:
                cut = s + max_chars
            out.append((s, cut))
            s = cut
            while s < e and text[s].isspace():
                s += 1
        if s < e:
            out.append((s, e))
    return out


def _words(text: str) -> set[str]:
    return {t for t in tokenize(text) if len(t) >= 3}


def query_terms(query: str) -> list[str]:
    """Distinct stems of the query words of 3+ characters that are not stopwords.

    If every word is a stopword, all words of 3+ characters are used."""
    raw = [w for w in _WORD.findall(query.lower()) if len(w) >= 3]
    kept = [w for w in raw if w not in STOPWORDS] or raw
    return list(dict.fromkeys(t for w in kept for t in tokenize(w)))


def best_excerpt(text: str, query: str, max_chars: int = 280) -> tuple[str, int]:
    """(excerpt, offset): the sentence with most distinct query tokens plus following ones."""
    if len(text) <= max_chars:
        return text, 0
    wanted = set(query_terms(query))
    spans = _split_sentences(text, max_chars)
    best, best_score = 0, 0
    for i, (s, e) in enumerate(spans):
        score = len(wanted & _words(text[s:e]))
        if score > best_score:
            best, best_score = i, score
    if best_score == 0:
        start = 0
        end = text.rfind(" ", 0, max_chars)
        if end <= 0:
            end = max_chars
    else:
        start, end = spans[best]
        for _, e in spans[best + 1:]:
            if e - start > max_chars:
                break
            end = e
    body = text[start:end].rstrip()
    end = start + len(body)
    return ("… " if start > 0 else "") + body + (" …" if text[end:].strip() else ""), start
