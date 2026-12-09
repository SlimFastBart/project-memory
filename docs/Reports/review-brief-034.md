# Review brief for task 034
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: f1ba7f6f1b1db3e648b5f65ba9828e82f5a8d076 (git diff f1ba7f6f1b1db3e648b5f65ba9828e82f5a8d076...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-034.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md       |   8 ++
 docs/Reports/034.md     |  58 ++++++++++++
 tests/test_api_edges.py | 228 ++++++++++++++++++++++++++++++++++++++++++++++++
 3 files changed, 294 insertions(+)
```

## Spec
```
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
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 86s, verify 29s

Task 034: edge cases of the upload and ask endpoints. No bug found, so no production change.

## Changed files
- tests/test_api_edges.py (new, 25 tests)
- docs/DECISIONS.md (entry 040)
- docs/Reports/034.md (this report)

## Test result
`uv run --with pytest --with numpy python -m pytest -q`: 463 passed, 1 skipped. The new file alone: 25 passed. No network, no model (fake runner, fake embedder).

## Acceptance criteria
| N | criterion | test |
|---|-----------|------|
| 1 | Per case: already tested, or added (list below) | see the case list |
| 2 | No upload ends outside the uploads folder | test_1_traversal_and_absolute_names_stay_in_folder (lists the folder and its parent for all four names) |
| 3 | Bug found has a before/after test; else the decision says so | No bug found; decision 040 says so |
| 4 | Whole suite green, no network, no model | 463 passed, 1 skipped; tests use fakes |

## Case list
Upload names:
- "../x.md", "..\x.md": already tested in tests/test_upload.py (test_3, with other names); also added in tests/test_api_edges.py (test_1, folder listing asserted)
- "/etc/x.md", "C:\x.md": added in tests/test_api_edges.py (test_1)
- 101 characters: added (test_2)
- "a.md.exe": added (test_3)
- "my notes v1.md": added (test_4)
- Polish letter: added (test_5); refused with 400 today, behaviour pinned, not changed
- empty name: already tested in tests/test_upload.py (test_3)
- no name at all: added (test_6)
- ".PDF": already tested in tests/test_upload.py (test_3); ".MD": added (test_7)

Upload bodies:
- empty: already tested in tests/test_upload.py (test_4)
- 1 byte over the limit without content-length: added (test_8); the existing test_4 does not prove the header was absent
- ".pdf" that is not a PDF: already tested in tests/test_upload.py (test_3)
- ".md" with invalid UTF-8: already tested in tests/test_upload.py (test_3)
- PDF with valid header and no readable page: added (test_9; the indexed/warning keys with a fake `contains` were already in tests/test_pdf_robust.py test_5)
- whitespace-only Markdown: added (test_10)

Upload behaviour:
- same name twice: added (test_11)
- delete of a missing file (404): already tested in tests/test_upload.py (test_5); also test_12
- delete then ask finds nothing: added (test_13, search and ask)

Ask and search:
- blank and whitespace-only question: already tested in tests/test_api.py (test_invalid_input_is_422); also test_14
- limit 0 and 11: already tested in tests/test_api.py; /search in tests/test_multi_corpus.py; also test_15
- unknown corpus: already tested in tests/test_multi_corpus.py; unknown model: already tested in tests/test_model_select.py; both also in test_16
- 5000-character question: added (test_17)
- punctuation-only question: added (test_18)
- GET /search with blank q: already tested in tests/test_multi_corpus.py (only with corpora); added without corpora (test_19)

## Left to do
- Nothing required. Optional, owner's call: non-ASCII upload names (e.g. Polish letters) are refused; accepting them would change the name pattern and needs a decision.
Stats: build 86s, verify 29s

```
