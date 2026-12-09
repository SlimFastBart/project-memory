"""String assertions on the page source for the highlighted excerpt (no browser)."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "docsearch" / "static" / "index.html").read_text(encoding="utf-8")


def test_6_page_highlights_without_innerhtml():
    assert "innerHTML" not in PAGE
    assert 'createElement("mark")' in PAGE
    assert "s.excerpt" in PAGE
    assert "w.length >= 3" in PAGE and "slice(0, 5)" in PAGE
    assert re.search(r"mark \{[^}]*var\(--hl\)", PAGE)
    assert "appendHighlighted(fp, s.text" in PAGE


def test_11_page_terms_and_details():
    assert "Show the whole fragment" in PAGE
    assert "data.terms" in PAGE and "startsWith" in PAGE
    assert 'createElement("mark")' in PAGE and "innerHTML" not in PAGE
