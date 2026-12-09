# Review brief for task 016
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 8dfdefcd9fe76a106a22695c6b54bdd937f24413 (git diff 8dfdefcd9fe76a106a22695c6b54bdd937f24413...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-016.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md              |  9 ++++++++-
 docs/Reports/016.md            | 18 ++++++++++++++++++
 docsearch/static/index.html    | 12 ++++++++++--
 tests/test_page_search_mode.py | 36 ++++++++++++++++++++++++++++++++++++
 4 files changed, 72 insertions(+), 3 deletions(-)
```

## Spec
```
# Task 016: page in search-only mode looks like a search page

Status: todo   Depends on: 015   Model: sonnet   Turns: 50

## Goal
Owner tested the Docker demo in a browser (no model). Three things look wrong in search-only mode: the note "No model found. Install Claude Code and run claude login ..." under the form, an empty model select next to the question field, and the tagline "Questions about <title>, answered with sources". Fix only these three, only when /backends returns empty options. With a model, the page looks and works exactly as before.

## Scope
- docsearch/static/index.html only (plus tests and the decision entry).
  - Search-only mode (the page already detects empty options from /backends): hide the element #model-note (keep the hidden attribute set, never show it in this mode); hide the <select id="model"> (hidden attribute); change the button text from "Ask" to "Search"; set the tagline to "Search in <title>" (title of the selected corpus, updated when the corpus changes); keep the existing fallback note "No answer model is available here, showing the matching fragments." above the results.
  - Model mode: unchanged (button "Ask", tagline "Questions about <title>, answered with sources", the model note shown as today when there is no usable model but the page is not in search-only mode, if that case exists in the code).
  - The input placeholder in search-only mode: "Search the documentation" (model mode keeps its placeholder).
- tests/test_multi_corpus.py or a new tests/test_page_search_mode.py: string assertions on the page source (no browser available). If the page script is structured so a function can be unit-tested with Vitest-like tooling, do not add tooling; string assertions are enough.
- docs/DECISIONS.md: next entry (context: owner saw model-oriented texts in the no-model demo; decision: search-only mode hides the model note and select and renames button and tagline; consequence: checked by string assertions and by the owner in a browser).

## Do not touch
- Everything else: docsearch/*.py, eval/, corpus/, Dockerfile, docker-compose.yml, README.md, docs/STATE.md.

## Acceptance criteria
1. The page source contains the text "Search in " and the button text "Search" set in a code path guarded by the search-only condition, and still contains "Ask", "answered with sources" and the model note text for model mode.
2. In search-only mode the script sets the hidden property of #model and #model-note and never removes hidden from #model-note there (assert by the structure of the code: the search-only branch contains modelNote.hidden = true and the select hidden assignment).
3. The placeholder text "Search the documentation" appears in the page source.
4. Existing tests stay green (333 plus new); no browser, server or model in tests.

## Tests
One test per criterion. Tests of new behaviour fail before the change; say so in the decision entry.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 31s, verify 8s

| N | criterion | test |
|---|-----------|------|
| 1 | "Search in " and button "Search" in the search-only path; "Ask", "answered with sources", model note kept | test_search_wording_guarded_and_model_wording_kept |
| 2 | search-only branch sets modelNote.hidden = true and modelSelect.hidden = true, never shows the note | test_search_only_hides_select_and_note |
| 3 | placeholder "Search the documentation" present (model placeholder kept) | test_search_only_placeholder (also test_fallback_note_kept for the retained fallback line) |
| 4 | existing tests green, no browser/server/model | full run: 337 passed (333 + 4 new) |

Changed files: docsearch/static/index.html, tests/test_page_search_mode.py (new), docs/DECISIONS.md (entry 019), Docs/Reports/016.md.

Test result: `uv run --with pytest --with numpy python -m pytest -q` -> 337 passed.

Left to do: owner checks the look in a browser. I did not run the new tests against the old page; the decision entry says they fail before the change because that follows from the old source.
Note: if /backends itself fails, the page still shows the model note (unchanged).
Stats: build 31s, verify 8s

```
