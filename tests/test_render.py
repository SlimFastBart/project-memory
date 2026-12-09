import re
from pathlib import Path

from fastapi.testclient import TestClient

from docsearch.api import PAGE, create_app
from docsearch.ask import REFUSAL, ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.render import parse_answer


class FakeIndex:
    def search(self, query, limit):
        return [Result(Chunk("d.md#0", "d.md", "T", ("Intro",), "alpha text"), 1.0)]


def _types(spans):
    return [s["type"] for s in spans]


def test_036_1_bold_italic_code_in_order():
    blocks = parse_answer("A **bold** and *it* and `code`.")
    assert len(blocks) == 1 and blocks[0]["type"] == "paragraph"
    spans = blocks[0]["spans"]
    assert _types(spans) == ["text", "bold", "text", "italic", "text", "code", "text"]
    assert [s["value"] for s in spans] == ["A ", "bold", " and ", "it", " and ", "code", "."]


def test_036_2_list_with_cite():
    blocks = parse_answer("- one [1]\n- two")
    assert len(blocks) == 1 and blocks[0]["type"] == "list"
    items = blocks[0]["items"]
    assert len(items) == 2
    assert {"type": "cite", "value": "1"} in items[0]
    assert items[1] == [{"type": "text", "value": "two"}]


def test_036_3_blank_line_splits_paragraphs():
    blocks = parse_answer("first\n\nsecond")
    assert [b["type"] for b in blocks] == ["paragraph", "paragraph"]


def test_036_4_cite_with_two_numbers():
    spans = parse_answer("See [1, 3].")[0]["spans"]
    assert [s["value"] for s in spans if s["type"] == "cite"] == ["1", "3"]


def test_036_5_unmatched_markers_stay_text():
    for src in ("**unclosed", "a * b", "*"):
        spans = parse_answer(src)[0]["spans"]
        assert _types(spans) == ["text"] and spans[0]["value"] == src


def test_036_6_html_and_heading_stay_text_and_only_five_types():
    for src in ("<b>x</b>", "# not a heading"):
        spans = parse_answer(src)[0]["spans"]
        assert spans == [{"type": "text", "value": src}]
    mixed = parse_answer("- **a** *b* _c_ `d` [1]\n\ntext")
    seen = set()
    for b in mixed:
        for spans in (b["items"] if b["type"] == "list" else [b["spans"]]):
            seen |= set(_types(spans))
    assert seen <= {"text", "bold", "italic", "code", "cite"}


def test_036_7_api_returns_answer_blocks_and_refusal_empty():
    c = TestClient(create_app(FakeIndex(), lambda p: ModelAnswer("Use **alpha** [1].", 0.01, 1.5)))
    body = c.post("/ask", json={"question": "q"}).json()
    assert body["answer"] == "Use **alpha** [1]."
    assert body["answer_blocks"] == parse_answer("Use **alpha** [1].")
    c = TestClient(create_app(FakeIndex(), lambda p: ModelAnswer(REFUSAL, 0, 0)))
    body = c.post("/ask", json={"question": "q"}).json()
    assert body["refused"] is True and body["answer_blocks"] == [] and body["answer"]


def test_036_8_page_reads_blocks_without_innerhtml_and_falls_back():
    html = Path(PAGE).read_text(encoding="utf-8")
    assert "answer_blocks" in html
    assert "innerHTML" not in html
    assert "createElement" in html and "textContent" in html
    assert re.search(r"formatAnswer\(data\.answer", html)  # fallback to the plain answer


def test_036_9_this_file_starts_nothing():
    src = Path(__file__).read_text(encoding="utf-8")
    for bad in ("subprocess", "uvicorn", "socket", "os.system"):
        assert bad not in src.replace('"' + bad + '"', "")
