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