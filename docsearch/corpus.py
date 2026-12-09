import sys
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass(frozen=True)
class Document:
    path: str
    title: str
    text: str


def _title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def _pdf_text(file: Path) -> str:
    """One "## Page N" section per page with text; "" if there is none or the file cannot be opened.

    A page that raises is skipped; one stderr line tells how many and the first error.
    """
    try:
        reader_pages = PdfReader(file).pages
        count = len(reader_pages)
    except Exception:
        return ""
    pages = []
    failed, first_error = 0, ""
    for i in range(count):
        try:
            pages.append((reader_pages[i].extract_text() or "").strip())
        except Exception as e:
            pages.append("")
            failed += 1
            first_error = first_error or type(e).__name__
    if failed:
        print(
            f"docsearch: {file.name}: skipped {failed} page(s) that could not be read "
            f"(first error: {first_error})",
            file=sys.stderr,
        )
    sections = []
    for number, page in enumerate(pages, 1):
        if not page:
            continue
        body = "\n".join(
            "\\" + line if line.startswith("#") else line for line in page.splitlines()
        )
        sections.append(f"## Page {number}\n\n{body}\n\n")
    if not sections:
        return ""
    return f"# {file.stem}\n\n{''.join(sections)}".strip() + "\n"


def corpus_files(root: Path) -> list[Path]:
    """The Markdown and PDF files under root (nothing is read)."""
    root = Path(root)
    if not root.is_dir():
        return []
    return [f for pattern in ("*.md", "*.pdf") for f in root.rglob(pattern) if f.is_file()]


def read_document(root: Path, file: Path, prefix: str = "") -> Document | None:
    """Read one corpus file; None when it has no text."""
    path = prefix + file.relative_to(root).as_posix()
    if file.suffix.lower() == ".pdf":
        text = _pdf_text(file)
        return Document(path, file.stem, text) if text else None
    text = file.read_bytes().decode("utf-8", errors="replace")
    if not text.strip():
        return None
    return Document(path, _title(text, file.stem), text)


def load_corpus(root: Path, prefix: str = "") -> list[Document]:
    root = Path(root)
    docs = [read_document(root, f, prefix) for f in corpus_files(root)]
    return sorted((d for d in docs if d), key=lambda d: d.path)
