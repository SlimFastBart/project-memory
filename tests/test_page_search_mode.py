"""String assertions on the page source for search-only mode (no browser)."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "docsearch" / "static" / "index.html").read_text(encoding="utf-8")


def _search_only_branch():
    m = re.search(r"\} else \{\s*// Search-only mode.*?\n    \}\n", PAGE, re.S)
    assert m, "search-only branch not found"
    return m.group(0)


def test_search_wording_guarded_and_model_wording_kept():
    branch = _search_only_branch()
    assert "noModel = true;" in branch
    assert 'button.textContent = "Search"' in branch
    assert '"Search in "' in PAGE and "noModel" in PAGE.split('"Search in "')[0][-60:]
    for text in ("Ask", "answered with sources", "No model found."):
        assert text in PAGE


def test_search_only_hides_select_and_note():
    branch = _search_only_branch()
    assert "modelNote.hidden = true;" in branch
    assert "modelSelect.hidden = true;" in branch
    assert "modelNote.hidden = false" not in branch


def test_search_only_placeholder():
    assert "Search the documentation" in PAGE
    assert 'placeholder="Ask about the documentation"' in PAGE


def test_fallback_note_kept():
    assert "Search only: showing the matching fragments." in PAGE
