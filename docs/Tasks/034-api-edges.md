# Task 034: edge cases of the upload and ask endpoints

Status: todo   Depends on: 033   Model: sonnet   Turns: 60

## Goal
The owner wants the flagship tool to hold up against odd input, because strangers will upload files and type odd questions. This task adds the missing edge-case tests of docsearch/api.py and fixes only what a new test proves broken.

## Scope
- First read tests/test_upload.py and the other api tests and list in the report which of the cases below already have a test (one line each). Add tests ONLY for the missing ones, in tests/test_api_edges.py (new). Use the existing test client and fakes; no model, no network.
- Cases (use all that are missing):
  Upload names: "../x.md", "..\\x.md", an absolute path "/etc/x.md" and "C:\\x.md", a name with 101 characters, a name with a double extension "a.md.exe", a name with a space and a dot ("my notes v1.md"), a Polish letter in the name, an empty name, no name at all, upper-case extension ".MD" and ".PDF".
  Upload bodies: empty, 1 byte over the limit sent WITHOUT a content-length header, a ".pdf" whose body is not a PDF, a ".md" with invalid UTF-8 bytes, a PDF with a valid header but no readable page (response has indexed false and a warning), a Markdown file that contains only whitespace.
  Upload behaviour: the same name uploaded twice (second answer reports changed 1, not added), delete of a file that does not exist (404), delete then ask finds nothing from it.
  Ask and search: blank and whitespace-only question (400 or 422 as today), limit 0 and 11 (rejected), an unknown corpus and an unknown model (400), a 5000-character question does not crash the server, a question with only punctuation, GET /search with a blank q.
- If a new test shows a real bug (a 500, a path outside the uploads folder, a wrong count), fix it with the smallest change in docsearch/api.py, and the test must fail before and pass after. If there is no bug, there is no production change.
- docs/DECISIONS.md next entry (context: strangers will upload files; decision: edge-case suite; consequence: the list of cases covered, and any bug found and fixed with its fix).

## Do not touch
- docsearch/*.py other than api.py and only for a proven bug, eval/, corpus/, README.md, docs/STATE.md, static/index.html, existing tests.

## Acceptance criteria
1. The report lists, per case above, "already tested in <file>" or "added in tests/test_api_edges.py".
2. No uploaded file can end up outside the uploads folder (a test asserts the folder listing after the traversal names).
3. A bug found by a new test has a fix with a before/after test; if none was found the decision says so.
4. Whole suite green; no network, no model.

## Tests
As listed.