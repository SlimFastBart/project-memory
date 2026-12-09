# Review brief for task 023
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 751b50a697d6a136264167db3b2a0cfcbd1224e7 (git diff 751b50a697d6a136264167db3b2a0cfcbd1224e7...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-023.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md                                  |   8 ++
 docs/Reports/023.md                                |  21 ++++
 docsearch/api.py                                   |   8 +-
 docsearch/cli.py                                   |   2 +-
 docsearch/corpus.py                                |  24 +++-
 docsearch/live.py                                  |   3 +
 docsearch/static/index.html                        |   8 ++
 ...ers-qfirst-ustawa-bm25-holdout-qwen-ustawa.json |  62 +++++++++++
 .../answers-qfirst-ustawa-bm25-holdout-qwen.log    | Bin 0 -> 416 bytes
 .../answers-qfirst-ustawa-bm25-main-claude.log     |   0
 tests/test_pdf_robust.py                           | 122 +++++++++++++++++++++
 11 files changed, 254 insertions(+), 4 deletions(-)
```

## Spec
```
# Task 023: one bad PDF page must not hide the whole PDF; upload tells when nothing was indexed

Status: todo   Depends on: 022   Model: sonnet   Turns: 70

## Goal
Real-world test: the official Irish "Rules of the Road" PDF (268 pages, 13.5 MB) was uploaded through POST /upload. The server answered {"ok": true, "added": 0, ...} but nothing was searchable. Cause: pypdf raises LimitReachedError ("Reached maximum number of tokens per stream") on one page, docsearch/corpus.py _pdf_text catches every exception around the whole document and returns "", so the entire PDF is silently dropped. Two defects: (1) one failing page loses the whole file, (2) the upload answers "ok" without saying that the file added nothing to the index.

## Scope
- docsearch/corpus.py: _pdf_text extracts page by page; a page whose extraction raises any Exception is skipped (as if it had no text), the other pages are kept with their real page numbers ("## Page N" keeps the physical number). A failure to open the PDF at all (PdfReader raises) still gives "". After a PDF is processed, when pages were skipped because of errors, write ONE line to stderr: "docsearch: <file name>: skipped N page(s) that could not be read (first error: <exception class name>)". No output when no page failed. The function signature of load_corpus and Document stays the same; the stderr line is the only new output. Do not change the text produced for a PDF whose pages all extract fine (a test pins this with a fake reader).
- docsearch/api.py: POST /upload: after sync, the answer gets a key "indexed" (bool): true when the uploaded file name is part of the index, false when it is not (for example a PDF without any extractable text or an empty .md). When it is false the answer also carries "warning": "no searchable text was found in this file". An identical re-upload (sync reports nothing changed) is still "indexed": true when the file is in the index. To know this, create_app's uploads dict gets an optional callable "contains" (name -> bool); when it is missing "indexed" is not added and nothing else changes. DELETE answers unchanged.
- docsearch/cli.py: when serve builds the uploads dict from the LiveIndex, pass "contains": a function that tells whether a document with that path (the file name; the uploads corpus uses no prefix) is in the LiveIndex's current manifest or index (use the public data the LiveIndex already keeps; if there is none, add a tiny read-only method contains(path) to docsearch/live.py and say so in the decision entry; do not change its sync behaviour).
- docsearch/static/index.html: when the upload answer has "warning", show it in the upload status line in the error style instead of the success text; the file stays in the list so the owner can remove it.
- tests/test_pdf_robust.py (new), extend tests/test_upload.py only through the new file where possible.
- docs/DECISIONS.md next entry (context: the Irish PDF; decision: per-page error isolation, stderr note, upload reports indexed or not; consequence: a skipped page is not searchable and is not retried; pypdf stream limits are not raised).

## Do not touch
- eval/, corpus/ contents, bm25.py, chunking.py, ask.py, judge.py, README.md, docs/STATE.md, Dockerfile, compose files, the existing test files except for one-line key additions that existing exact-key assertions force.

## Acceptance criteria
1. With a fake PdfReader (monkeypatch docsearch.corpus.PdfReader) whose three pages are "alpha", an extract_text that raises LimitReachedError, and "gamma": load_corpus returns one document containing "## Page 1" with alpha and "## Page 3" with gamma and no "## Page 2"; stderr (capsys) has exactly one line with "skipped 1 page(s)" and "LimitReachedError".
2. With a fake reader whose pages all work the document text equals the old format exactly ("# <stem>\n\n## Page 1\n\n...") and nothing is written to stderr.
3. If PdfReader itself raises, load_corpus drops that PDF as before (no exception, no document).
4. A PDF where every page fails gives no document (empty text) and the stderr line says "skipped 3 page(s)".
5. POST /upload with a fake "contains" returning False answers 200 with "indexed": false and the "warning" text; with True answers "indexed": true and no warning; without "contains" the answer has neither key.
6. serve --uploads-dir with a real LiveIndex (bm25, injected fake embedder, as the existing upload test does): uploading a small .md gives "indexed": true; uploading a file named empty.md with only whitespace gives "indexed": false with the warning (the whitespace-only .md must still be accepted by the existing name and utf-8 rules).
7. The page source contains "warning" handling in the upload code (string assertion) and still no innerHTML.
8. Existing tests stay green (378 plus new); no network, no model.

## Tests
One test per criterion. Tests of new behaviour fail before the change; say so in the decision entry.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 119s, verify 51s

| N | criterion | test |
|---|-----------|------|
| 1 | bad page skipped, real page numbers, one stderr line | test_pdf_robust.py::test_1_bad_page_is_skipped |
| 2 | all-good PDF text unchanged, no stderr | test_pdf_robust.py::test_2_good_pdf_unchanged |
| 3 | PdfReader raising drops the PDF | test_pdf_robust.py::test_3_reader_failure_drops_pdf |
| 4 | all pages fail: no document, "skipped 3 page(s)" | test_pdf_robust.py::test_4_all_pages_fail |
| 5 | upload "indexed"/"warning" with and without "contains" | test_pdf_robust.py::test_5_indexed_key |
| 6 | serve with real LiveIndex: small .md true, whitespace .md false + warning | test_pdf_robust.py::test_6_serve_reports_indexed |
| 7 | page source has warning handling, no innerHTML | test_pdf_robust.py::test_7_page_source |
| 8 | existing tests green, no network or model | full run: 385 passed (378 + 7 new) |

Changed files: docsearch/corpus.py, docsearch/api.py, docsearch/cli.py, docsearch/live.py (new read-only `contains(path)`, no public manifest existed), docsearch/static/index.html, tests/test_pdf_robust.py (new), docs/DECISIONS.md (entry 027), Docs/Reports/023.md.

Test result: `uv run --with pytest --with numpy python -m pytest -q` gives 385 passed, 1 warning (httpx deprecation, pre-existing).

Left to do: the "fails before the change" claim in decision 027 is from reasoning about the old code (tests 1, 4, 5, 6, 7 need new behaviour). I did not run the new tests against the old code. The page change was checked by string assertion only, not in a browser. The real Irish PDF was not re-uploaded.
Stats: build 119s, verify 51s

```
