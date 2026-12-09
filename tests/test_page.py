import re
from pathlib import Path

from fastapi.testclient import TestClient

from docsearch.api import PAGE, create_app
from docsearch.ask import ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk


class FakeIndex:
    def search(self, query, limit):
        c = Chunk("d.md#0", "d.md", "T", ("Intro",), "alpha text")
        return [Result(c, 1.0)]


def _client():
    return TestClient(create_app(FakeIndex(), lambda prompt: ModelAnswer("Use alpha [1].", 0.01, 1.5)))


def _html() -> str:
    return Path(PAGE).read_text(encoding="utf-8")


def test_root_serves_html_with_input_and_button():
    r = _client().get("/")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert "<input" in r.text and "<button" in r.text


def test_page_has_no_external_url_and_no_innerhtml():
    html = _html()
    assert "http://" not in html and "https://" not in html
    assert "innerHTML" not in html


def test_page_has_state_strings():
    html = _html()
    # "Thinking" became "Searching the documentation" in the task 018 restyle
    for s in ("Searching the documentation", "No answer in the documentation", "The model call failed", "Type a question"):
        assert s in html


def _without_comments(html: str) -> str:
    html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    html = re.sub(r"/\*.*?\*/", "", html, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", html)


def test_018_2_no_unsafe_apis_or_inline_handlers_or_urls():
    html = _without_comments(_html())
    for bad in ("innerHTML", "insertAdjacentHTML", "outerHTML", "document.write"):
        assert bad not in html
    assert not re.search(r"<[^>]*\son\w+\s*=", html, flags=re.I)
    assert "http://" not in html and "https://" not in html


def test_018_3_theme_viewport_lang_aria_and_narrow_layout():
    html = _html()
    for s in ('prefers-color-scheme: dark', '<meta name="viewport"', 'lang="en"', "aria-live"):
        assert s in html
    css = re.search(r"<style>(.*?)</style>", html, flags=re.S).group(1)
    for px in re.findall(r"(?<![-\w])(?:width|min-width)\s*:\s*(\d+)px", css):
        assert int(px) <= 360
    assert "max-width: 760px" in css


def test_018_4_example_buttons_and_retry():
    html = _html()
    assert len(re.findall(r'<button type="button" class="example">', html)) >= 3
    assert "Retry" in html and "retry" in html


def test_018_5_chip_formatting_function():
    html = _html()
    m = re.search(r"function formatAnswer\(text, count\) \{(.*?)\n  \}\n", html, flags=re.S)
    assert m, "formatAnswer must be a pure function in the file"
    body = m.group(1)
    assert r"/\[(\d+)\]/g" in body
    assert "n >= 1 && n <= count" in body  # unknown number: ok = false, no throw
    assert "document" not in body
    assert 'className = "chip' in html or '"chip"' in html


def test_018_6_refusal_and_error_have_own_classes():
    html = _html()
    assert ".card.refusal" in html and ".card.error" in html
    assert '"card refusal"' in html and '"card error"' in html


def test_018_8_this_file_starts_nothing():
    src = Path(__file__).read_text(encoding="utf-8")
    for bad in ("subprocess", "uvicorn", "playwright", "selenium", "os.system"):
        assert bad not in src.replace('"' + bad + '"', "")


def test_ask_and_health_unchanged():
    c = _client()
    assert c.get("/health").json() == {"status": "ok"}
    r = c.post("/ask", json={"question": "What is alpha?"})
    assert r.status_code == 200
    assert r.json()["answer"] == "Use alpha [1]."
    assert c.post("/ask", json={"question": " "}).status_code == 422
