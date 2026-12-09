# Task 030: page hints for the upload box (empty uploads, file chosen but not added)

Status: todo   Depends on: 029   Model: sonnet   Turns: 60

## Goal
Owner test of the page on 2026-12-08: a PDF was chosen in the file box but "Add file" was not pressed. The question then answered "I don't know based on the documentation" at 0.0 s and 0 USD, which looks like a broken document, but the corpus "Your uploads" was simply empty. Two honest messages are missing. No change to retrieval, prompts, limits or models.

## Scope
- docsearch/static/index.html only (plus tests). Existing page style, DOM methods only (no innerHTML), same status-line element the upload box already uses.
- A. Empty uploads: when the selected corpus is "uploads" and the list of uploaded files (the page already reads GET /uploads or the upload list) is empty, pressing Ask (or Enter) does NOT call /ask or /search. It shows in the answer area the text "No files uploaded yet. Choose a file above and press Add file." in the existing neutral note style (not the refusal style). Once at least one file is listed, Ask works as today.
- B. File chosen but not added: when the file input has a file and Add file was not pressed, the upload status line shows "Press Add file to upload <file name>." (file name inserted with textContent). It appears as soon as a file is chosen and disappears after a successful upload or when the choice is cleared. If the user presses Ask in this state the question still runs (when the corpus is not empty); the hint stays visible. When the corpus is "uploads" and empty, rule A applies (and the hint stays visible, so both messages are consistent).
- tests/test_page_upload_hints.py (new): source-string assertions in the style of the existing page tests: the two message strings are present; the page has no innerHTML; the empty-uploads check happens before the fetch to /ask (assert on the order of the check and the fetch call in the script text, as far as a string test can); the hint uses textContent for the file name. If the repo already has a browser-free JS test setup for the page, use it instead; do not add a new tool or dependency.
- docs/DECISIONS.md next entry (context: the owner test; decision: two client-side hints, nothing else changes; consequence: uploads limit, prompts and baselines untouched; a server-side message for an empty corpus was considered and left out to keep the API unchanged).

## Do not touch
- eval/, corpus/, docsearch/*.py, README.md, docs/STATE.md, Dockerfile, compose files, existing tests except one-line additions that exact-string assertions force.

## Acceptance criteria
1. Page source contains the exact strings "No files uploaded yet. Choose a file above and press Add file." and "Press Add file to upload ".
2. With corpus uploads selected and an empty list the Ask handler returns before any fetch to /ask or /search (string-order assertion or JS test).
3. The file name reaches the DOM only through textContent; the page still contains no innerHTML.
4. The existing page tests stay green; no network, no model; total tests grow by the new ones.

## Tests
As listed; tests of new behaviour fail before the change; say so in the decision entry.