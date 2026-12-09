import socket
import subprocess
import tomllib
from pathlib import Path

from docsearch.chunking import chunk_corpus
from docsearch.corpus import load_corpus


def _write_pdf(path: Path, pages: list[str]) -> None:
    """Tiny PDF: one Helvetica content stream per page, one text line per "\\n"."""
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "",  # page tree, filled in below
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    kids = []
    for text in pages:
        ops = ""
        if text:
            shown = " T* ".join(f"({line}) Tj" for line in text.split("\n"))
            ops = f"BT /F1 12 Tf 14 TL 72 720 Td {shown} ET"
        number = len(objects) + 1
        kids.append(f"{number} 0 R")
        objects.append(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {number + 1} 0 R >>"
        )
        objects.append(f"<< /Length {len(ops)} >>\nstream\n{ops}\nendstream")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"

    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n".encode("ascii")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii")
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode("ascii")
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref}\n%%EOF\n"
    ).encode("ascii")
    path.write_bytes(out)


def _two_pages(root: Path) -> None:
    _write_pdf(root / "b.pdf", ["First page text", "Second page text"])


def test_pypdf_is_a_dependency():
    pyproject = Path(__file__).parent.parent / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    assert "pypdf" in data["project"]["dependencies"]


def test_markdown_and_pdf_are_sorted_by_path(tmp_path):
    (tmp_path / "a.md").write_text("# A\n\ntext\n", encoding="utf-8")
    _two_pages(tmp_path)
    docs = load_corpus(tmp_path)
    assert [d.path for d in docs] == ["a.md", "b.pdf"]
    assert docs[1].title == "b"


def test_pdf_text_has_one_section_per_page(tmp_path):
    _two_pages(tmp_path)
    [doc] = load_corpus(tmp_path)
    assert doc.text == "# b\n\n## Page 1\n\nFirst page text\n\n## Page 2\n\nSecond page text\n"


def test_empty_page_is_skipped_and_numbers_stay(tmp_path):
    _write_pdf(tmp_path / "b.pdf", ["First", "", "Third"])
    [doc] = load_corpus(tmp_path)
    headings = [line for line in doc.text.splitlines() if line.startswith("## ")]
    assert headings == ["## Page 1", "## Page 3"]


def test_hash_line_is_not_a_heading(tmp_path):
    _write_pdf(tmp_path / "b.pdf", ["Intro\n# Not a heading"])
    [chunk] = chunk_corpus(load_corpus(tmp_path))
    assert chunk.headings == ("b", "Page 1")
    assert "\\# Not a heading" in chunk.text


def test_chunk_carries_the_page(tmp_path):
    _two_pages(tmp_path)
    chunks = chunk_corpus(load_corpus(tmp_path))
    [second] = [c for c in chunks if c.headings == ("b", "Page 2")]
    assert "Second page text" in second.text


def test_pdf_without_text_or_unreadable_is_skipped(tmp_path):
    _write_pdf(tmp_path / "empty.pdf", ["", ""])
    (tmp_path / "broken.pdf").write_bytes(b"not a pdf")
    assert load_corpus(tmp_path) == []


def test_reading_pdf_uses_no_network_or_process(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("no network or process allowed")

    monkeypatch.setattr(socket, "socket", fail)
    monkeypatch.setattr(subprocess, "Popen", fail)
    _two_pages(tmp_path)
    assert len(chunk_corpus(load_corpus(tmp_path))) == 2
