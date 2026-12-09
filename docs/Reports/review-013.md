Review: PASS

I read the diff but did not run the tests. I rely on the report's figure of 319 passed. Every acceptance criterion has a matching change in the code and a named test in `tests/test_multi_corpus.py`.

**Acceptance criteria**
- **1–2 (`/corpora`, `/search`):** `docsearch/api.py` implements both as specified. `/search` returns `path`, `heading`, `page`, `text` and `score`. It never touches the runner, the trace or the metrics, and `docsearch/promtext.py` is untouched.
- **3 (page number):** `_page_of` scans the headings from the end and matches `Page N` exactly. That gives 7 for ("doc", "Page 7", "Section") and None when there is no such heading.
- **4 (`/search` errors):** a blank `q` returns 400 with `{"error": "query must not be empty"}`. An unknown corpus returns 400 with `{"error": "unknown corpus"}`. `limit` is bounded 1–10 with `Query`, so values outside that range return 422. The choice is recorded in DECISIONS.
- **5 (`/ask`):** the optional `corpus` field is accepted. An unknown corpus returns 400, and the chosen corpus's index is used. Every source carries `page`.
- **6 (no corpora):** `pick` falls back to the single index, so the app behaves as before.
- **7–8 (`serve`):**
  - `--corpora` is validated against `CORPORA`, and combining it with `--corpus` returns 2 with the usage text.
  - Each vector cache gets `-<name>` before the extension.
  - Titles and examples come from `corpora.json`. A missing file or entry falls back to the name and no examples.
  - The first corpus's retriever is passed as `index`.
  - `SERVE_USAGE` is updated.
- **9 (page):** the page now has `id="corpus"`, calls `/corpora` and `/search`, and carries the note "No answer model is available here, showing the matching fragments." The `<title>` no longer says FastAPI. Existing ids and classes are kept, and there are no external assets.
- **10 (`corpus/corpora.json`):** the content is identical to the spec.
- **11 (suite):** the report says 319 passed. The tests use fake runners and TestClient, so they start no server and call no real model.

**Frozen and forbidden files:** the diff stat shows none of them changed. `docs/STATE.md`, `eval/` and `tests/test_page.py` are not in it.

**Deviation:** the builder changed one expected value in `tests/test_api.py` to add `"page": None`. The spec's scope names only `tests/test_page.py`, but the spec also requires the new `page` key in `/ask` sources. That makes the old exact comparison fail, so the edit is unavoidable and minimal. I accept it, and the owner may want to confirm. The change is noted in DECISIONS entry 016 and in the report.

**Decision entry:** entry 016 has context, decision and consequence. It states that the new tests fail before the change and that the page was checked only by string assertions.

**Open for the owner, not a FAIL reason:** the page JavaScript was never run in a browser. That covers the selector, the example chips and the fragment fallback. The builder says so openly.

**Minor, no action needed:**
- The static example chips stay when a corpus has no examples. That is reasonable.
- `--corpora` with an empty string is rejected through the unknown-name check.
