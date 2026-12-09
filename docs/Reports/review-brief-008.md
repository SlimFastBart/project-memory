# Review brief for task 008
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 24717893c37075f74560f850fc01cc0400989091 (git diff 24717893c37075f74560f850fc01cc0400989091...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-008.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md        |   8 +++-
 docs/Reports/008.md      |  37 +++++++++++++++++
 docs/STATE.md            |   2 +-
 docsearch/corpus.py      |  27 ++++++++++++
 pyproject.toml           |   2 +-
 tests/test_pdf_corpus.py | 105 +++++++++++++++++++++++++++++++++++++++++++++++
 6 files changed, 178 insertions(+), 3 deletions(-)
```

## Spec
```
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
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 54s, verify 3s

| N | criterion | test |
|---|---|---|
| 1 | pyproject.toml lists pypdf in dependencies | test_pypdf_is_a_dependency |
| 2 | a.md and b.pdf give two Documents sorted by path; the PDF has path "b.pdf", title "b" | test_markdown_and_pdf_are_sorted_by_path |
| 3 | Exact Document text for a two-page PDF | test_pdf_text_has_one_section_per_page |
| 4 | Empty page 2 is skipped, pages 1 and 3 keep their numbers | test_empty_page_is_skipped_and_numbers_stay |
| 5 | A line starting with "#" is not a heading | test_hash_line_is_not_a_heading |
| 6 | The page 2 chunk has headings ("b", "Page 2") and the page text | test_chunk_carries_the_page |
| 7 | A PDF without text and broken.pdf give no Document and no exception | test_pdf_without_text_or_unreadable_is_skipped |
| 8 | Existing tests stay green; no server, connection or real model | test_reading_pdf_uses_no_network_or_process (PDF path only); the full suite run for the existing tests |

## Changed files

- pyproject.toml
- docsearch/corpus.py
- tests/test_pdf_corpus.py (new; includes the helper that writes tiny PDFs)
- docs/DECISIONS.md (entry 011)
- docs/STATE.md
- Docs/Reports/008.md

## Test result

`uv run --with pytest --with numpy python -m pytest -q`

- Before the change: 7 failed, 266 passed. The criterion 7 test already passed, because PDF files were not read at all.
- After the change: 273 passed, 1 warning (Starlette deprecation, from a dependency).

## What is left to do

- The new code was not run on corpus/ustawa/prawo-o-ruchu-drogowym-2024-1251.pdf. The page figures in the specification come from its own probe.
- eval-retrieval and eval-answers still refuse ustawa ("PDF reading is not available yet", docsearch/cli.py:114). cli.py was out of scope, so this needs its own task.
- Possible gap, seen by reading chunking.py and not tested: a page line that starts with ``` or ~~~ opens a code fence. Until a matching line, later "## Page N" headings are not read, so citations would show the wrong page. The specification asks to escape only "#".
Stats: build 54s, verify 3s

```
