from pathlib import Path

from docsearch.chunking import Chunk, chunk_corpus, split_document
from docsearch.corpus import Document, load_corpus


def doc(text, path="a.md", title="T"):
    return Document(path, title, text)


def test_two_sections():
    chunks = split_document(doc("## One\nfirst\n\n## Two\nsecond\n"))
    assert [(c.headings, c.text) for c in chunks] == [
        (("One",), "first"),
        (("Two",), "second"),
    ]


def test_nested_chains_and_drop():
    text = "# Intro\na\n## Install\nb\n### Linux\nc\n## Use\nd\n"
    chunks = split_document(doc(text))
    assert [c.headings for c in chunks] == [
        ("Intro",),
        ("Intro", "Install"),
        ("Intro", "Install", "Linux"),
        ("Intro", "Use"),
    ]


def test_hash_in_fence_is_not_heading():
    text = "## A\n```\n# not heading\n```\n~~~\n## nor this\n~~~\n"
    chunks = split_document(doc(text))
    assert len(chunks) == 1
    assert chunks[0].headings == ("A",)
    assert "# not heading" in chunks[0].text and "## nor this" in chunks[0].text


def test_preamble_and_empty_section():
    chunks = split_document(doc("before\n# H\n\n## Empty\n## Full\nx\n"))
    assert [(c.headings, c.text) for c in chunks] == [
        ((), "before"),
        (("H", "Full"), "x"),
    ]


def test_long_body_split_at_blank_lines():
    paras = ["a" * 10, "b" * 10, "c" * 10, "d" * 50]
    chunks = split_document(doc("\n\n".join(paras)), max_chars=25)
    assert [c.text for c in chunks] == ["a" * 10 + "\n\n" + "b" * 10, "c" * 10, "d" * 50]
    assert all(len(c.text) <= 25 for c in chunks[:2])


def test_fenced_block_with_blank_lines_stays_whole():
    code = "```\nx = 1\n\n\ny = 2\n```"
    chunks = split_document(doc("intro\n\n" + code + "\n\nafter"), max_chars=20)
    assert any(c.text == code for c in chunks)


def test_ids_in_order_and_deterministic():
    d = doc("x\n# H\ny\n## I\nz\n", path="sub/f.md")
    first = split_document(d)
    assert [c.id for c in first] == ["sub/f.md#0", "sub/f.md#1", "sub/f.md#2"]
    assert first == split_document(d)


def test_chunk_corpus_order_and_metadata():
    docs = [doc("# H\nx", "b.md", "B"), doc("# H\ny", "a.md", "A")]
    chunks = chunk_corpus(docs)
    assert chunks == [
        Chunk("b.md#0", "b.md", "B", ("H",), "x"),
        Chunk("a.md#0", "a.md", "A", ("H",), "y"),
    ]


def test_real_corpus_sanity():
    root = Path(__file__).resolve().parent.parent / "corpus" / "fastapi"
    docs = load_corpus(root)
    chunks = chunk_corpus(docs)
    assert len(chunks) > len(docs)
    assert all(c.text.strip() for c in chunks)
    for c in chunks:
        if len(c.text) > 1200:
            assert "\n\n" not in c.text or "```" in c.text or "~~~" in c.text
