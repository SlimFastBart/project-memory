"""String assertions on the page source for the upload hints (no browser)."""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "docsearch" / "static" / "index.html").read_text(encoding="utf-8")

EMPTY_MSG = "No files uploaded yet. Choose a file above and press Add file."
HINT_MSG = "Press Add file to upload "


def _ask_function():
    m = re.search(r"  function ask\(question\) \{.*?\n  \}\n", PAGE, re.S)
    assert m, "ask function not found"
    return m.group(0)


def test_message_strings_present():
    assert EMPTY_MSG in PAGE
    assert HINT_MSG in PAGE


def test_empty_uploads_check_returns_before_any_fetch():
    body = _ask_function()
    check = body.index('corpusSelect.value === "uploads" && uploadCount === 0')
    ret = body.index("return;", check)
    assert check < body.index(EMPTY_MSG) < ret
    for call in ("fetch(", "search(question)"):
        assert ret < body.index(call), call
    assert check < body.index("button.disabled = true;")


def test_empty_message_is_neutral_not_refusal():
    line = next(l for l in PAGE.splitlines() if EMPTY_MSG in l)
    assert "refusal" not in line and "error" not in line


def test_hint_uses_text_content_and_page_has_no_inner_html():
    line = next(l for l in PAGE.splitlines() if HINT_MSG in l)
    assert "uploadStatus.textContent" in line and "f.name" in line
    assert "innerHTML" not in PAGE


def test_hint_follows_file_choice_and_ask_keeps_it():
    assert 'uploadFile.addEventListener("change", updateUploadHint)' in PAGE
    assert "uploadStatus" not in _ask_function()
