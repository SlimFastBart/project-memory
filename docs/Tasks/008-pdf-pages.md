# Task 008: read PDF files as page-labelled documents

Status: todo   Depends on: 007   Model: sonnet   Turns: 50

## Goal
Phase 2 adds PDF files to the corpus. A PDF with a text layer is turned into one Document whose text uses the Markdown heading format the chunker already understands, with one section per PDF page. Then every chunk of a PDF carries its page in its headings, and the citation line "[1] file.pdf | title > Page 24", the judge, the API and the MCP server show the page without any other change. Probe on the real file corpus/ustawa/prawo-o-ruchu-drogowym-2024-1251.pdf with pypdf: 167 pages, page 24 (the printed header says "Dziennik Ustaw - 24") has 3941 characters, no page is empty, no line starts with "#".

## Scope
- pyproject.toml: add "pypdf" to the dependencies list.
- docsearch/corpus.py, function load_corpus: besides *.md files it also reads *.pdf files (rglob), with pypdf PdfReader. The result stays sorted by path and the path stays relative to root in POSIX form. For a PDF the Document is: path = relative path, title = file stem, text built as "# {stem}\n\n" and then, for every page whose extracted text is not empty after strip(), "## Page {n}\n\n{text}\n\n" where n is the 1-based PDF page number (it stays the PDF number when an empty page is skipped) and text is the stripped page text; at the end the whole text is stripped and one "\n" is added. A line of page text that starts with "#" gets a backslash in front, so it is not read as a heading. A PDF without any text, and a .pdf file that pypdf cannot read (any exception while opening or extracting), gives no Document and no error. Markdown reading stays as it is.
- tests/test_pdf_corpus.py (new) and a small helper that writes tiny PDFs into tmp_path with raw PDF syntax (Helvetica text, one content stream per page; no binary file is committed and no extra dependency is added).
- docs/DECISIONS.md: append the next entry (context: phase 2; decision: a PDF becomes one Document with "## Page N" sections so the existing chunker and the citation line carry the page; consequence: scanned PDFs without a text layer give no document, OCR is not part of this phase; page text lines that start with "#" are escaped). docs/STATE.md: update the last session line.

## Do not touch
- docsearch/chunking.py, docsearch/metrics.py, docsearch/cli.py, eval/questions/*.json (frozen), eval/baseline/, the prompt rules in docsearch/ask.py.

## Acceptance criteria
1. pyproject.toml lists pypdf in dependencies.
2. A folder with a.md and b.pdf: load_corpus returns two Documents sorted by path, the PDF one with the path "b.pdf" and the title "b".
3. For a two-page PDF whose pages say "First page text" and "Second page text", the Document text equals "# b\n\n## Page 1\n\nFirst page text\n\n## Page 2\n\nSecond page text\n".
4. For a three-page PDF where page 2 has no text, the sections are "## Page 1" and "## Page 3" and there is no "## Page 2".
5. A page text line that starts with "#" does not produce a heading: after chunk_corpus the headings of its chunk are only ("b", "Page 1").
6. After chunk_corpus on the Document of criterion 3, the chunk of page 2 has the headings ("b", "Page 2") and its text contains "Second page text".
7. A PDF without text and a file named broken.pdf that contains the bytes b"not a pdf" give no Document and no exception.
8. Existing tests stay green; no test starts a server, opens a connection or calls a real model.

## Tests
One test per criterion in tests/test_pdf_corpus.py.