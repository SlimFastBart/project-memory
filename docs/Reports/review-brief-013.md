# Review brief for task 013
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 9277c3c993cd303d4d6770efe0eb78c825219015 (git diff 9277c3c993cd303d4d6770efe0eb78c825219015...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-013.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 corpus/corpora.json         |   3 +
 docs/DECISIONS.md           |  13 +++-
 docs/Reports/013.md         |  28 +++++++
 docsearch/api.py            |  63 +++++++++++++++-
 docsearch/cli.py            |  40 +++++++++-
 docsearch/static/index.html | 106 ++++++++++++++++++++++++---
 tests/test_api.py           |   2 +-
 tests/test_multi_corpus.py  | 174 ++++++++++++++++++++++++++++++++++++++++++++
 8 files changed, 412 insertions(+), 17 deletions(-)
```

## Spec
```
# Task 013: one server for several corpora, and a search-only endpoint for use without a model

Status: todo   Depends on: 012   Model: sonnet   Turns: 80

## Goal
Phase 5 of project-memory needs a public demo that starts with `docker compose up` and works without any language model: a visitor picks one of the three demo corpora (FastAPI, Docker, the Polish traffic act), types a question and sees the best matching fragments with file and page. When a model backend exists (Claude CLI or Ollama) the page still answers with citations as today. This task adds the serving side: several corpora in one server, a `/search` endpoint and a page that falls back to showing fragments.

## Scope
- corpus/corpora.json (new, exactly this content, UTF-8 without BOM):
  {"fastapi": {"title": "FastAPI documentation", "examples": ["How do I declare a query parameter with a default value?", "How do I run a task in the background after returning a response?", "How do I protect an endpoint with OAuth2 and a JWT token?"]},
   "docker": {"title": "Docker Compose and Engine documentation", "examples": ["How do I limit the memory of a container?", "What does depends_on do in a Compose file?", "How do I start a service only in some profiles?"]},
   "ustawa": {"title": "Prawo o ruchu drogowym (Dz.U. 2024 poz. 1251, a 2024 snapshot)", "examples": ["Co musi zrobić kierujący przed zmianą pasa ruchu?", "Kto ma pierwszeństwo na skrzyżowaniu równorzędnym?", "Czy pieszy ma pierwszeństwo na przejściu dla pieszych?"]}}
- docsearch/api.py:
  - create_app gets a new optional argument corpora: dict[str, dict] | None = None. Each entry is {"index": Retriever, "title": str, "examples": list[str]}. When it is None the app behaves exactly as before (one index, no corpus selection).
  - GET /corpora returns {"corpora": [{"name", "title", "examples"}, ...], "default": <first name>} when corpora is given, and {"corpora": [], "default": null} otherwise.
  - GET /search?q=...&corpus=...&limit=...: q must be non-blank (otherwise status 422 as FastAPI validation does or 400 with {"error": "query must not be empty"}; choose one and keep it); limit is an integer from 1 to 10, default 5; corpus is optional and defaults to the first corpus (or to the single index). An unknown corpus gives status 400 and {"error": "unknown corpus"}. The answer is {"corpus": name or null, "query": q, "results": [{"path", "heading", "page", "text", "score"}]} where heading is " > ".join(chunk.headings), page is the integer N of the last heading of the form "Page N" in chunk.headings or null, text is the chunk text and score is the result score. It never calls a model and never writes to the trace or the metrics except through a new counter-free path (do not change docsearch/promtext.py).
  - POST /ask: the request body gets an optional field corpus (string); an unknown corpus gives status 400 and {"error": "unknown corpus"}; the index of the chosen corpus is used. Each source in the answer gets the extra key "page" (integer or null, as above). Everything else in the answer stays as it is.
- docsearch/cli.py, command serve: new options `--corpora NAMES` (comma-separated corpus names, each one must be a known name from CORPORA) and `--corpus-root DIR` (default "corpus"). With --corpora the command builds one retriever per name with build_retriever(root / name, retriever, cache_for_name, use_rerank, embedder, reranker, dsn, connect, name=name) where cache_for_name is the --cache value with "-<name>" before the extension (so the vector caches of the corpora never collide), reads titles and examples from <corpus-root>/corpora.json when it exists (a missing file or missing entry gives the title equal to the name and no examples), and passes corpora=... to create_app (the first name is the default and its retriever is also passed as the single index argument). --corpora together with --corpus is refused: print SERVE_USAGE and return 2. Update SERVE_USAGE. Without --corpora nothing changes.
- docsearch/static/index.html: the page title and heading no longer say FastAPI; on load the page calls GET /corpora; when it lists more than one corpus a <select id="corpus"> is shown before the question field and the example chips change with the selected corpus; the selected corpus is sent as "corpus" with /ask and /search. The title text of the selected corpus appears in the tagline. When GET /backends reports no usable model option (empty options), the page does not call /ask: it calls /search and renders each result as a card with the path, the page ("page N") when there is one, the heading and the text, under a note "No answer model is available here, showing the matching fragments." When a model is available the page works as before. Keep the existing look and the existing element ids and classes; do not add external scripts, fonts or images.
- tests/test_multi_corpus.py (new). tests/test_page.py may change only assertions about the old FastAPI-specific title or tagline.
- docs/DECISIONS.md: append the next entry (context: the public demo has no model, three corpora, one container; decision: one server holds several corpora, /search returns fragments without a model, the page falls back to it when no backend exists; consequence: the demo retriever is chosen at start with --retriever, there is no per-request retriever, the page change was checked by string assertions and not in a browser).

## Do not touch
- eval/questions/*.json (frozen), eval/baseline/, the threshold files, docsearch/live.py, docsearch/mcp_server.py, docsearch/vectors.py, docsearch/hybrid.py, docsearch/bm25.py, docsearch/chunking.py, docsearch/corpus.py, docsearch/promtext.py, the prompt rules, the judge, the Ollama runner, docs/STATE.md.

## Acceptance criteria
Tests use TestClient with fake indexes and fake runners (as tests/test_page.py does); no test starts a server process, downloads a model or opens a connection.
1. GET /corpora on an app built with two corpora "a" and "b" returns both with title and examples and default "a"; on an app built without corpora it returns an empty list and a null default.
2. GET /search?q=alpha on that app returns the results of corpus "a"; with corpus=b the results of "b"; each result has path, heading, page, text and score, and no model was called (the fake runner records no call).
3. page is 7 for a chunk with headings ("doc", "Page 7"), and null for a chunk with headings ("doc", "Intro"); a chunk with headings ("doc", "Page 7", "Section") gives 7 (the last "Page N" heading wins when several exist, scanning from the end).
4. GET /search with an unknown corpus gives 400 and {"error": "unknown corpus"}; with a blank q it gives a client error status (400 or 422); with limit=11 or limit=0 a client error status; limit=2 returns at most 2 results.
5. POST /ask with corpus "b" uses the index of "b"; with an unknown corpus gives 400 {"error": "unknown corpus"}; the sources carry the "page" key.
6. An app built without corpora: /search works on the single index, /ask works as before, and the existing tests in tests/test_api.py and tests/test_page.py stay green.
7. serve --corpora fastapi,docker --corpus-root <tmp root> with two tiny corpora folders <root>/fastapi/a.md and <root>/docker/b.md, a corpora.json with a title for fastapi only, --runner fake, an injected uvicorn_run capture and an injected fake embedder: it returns 0, the app given to the capture answers GET /corpora with the titles (docker falls back to its name) and GET /search?q=<word of b.md>&corpus=docker returns b.md first; with --retriever vector the two vector caches are different files (<cache>-fastapi.npz and <cache>-docker.npz exist in a temporary cache folder).
8. serve --corpora x with an unknown name, and serve --corpora a --corpus b, each print the usage on stderr and return 2.
9. The page file contains the element id "corpus", the text "/corpora", the text "/search" and the text "No answer model is available here"; it does not contain the word "FastAPI" in its <title>.
10. corpus/corpora.json is valid JSON with the three names fastapi, docker, ustawa, each with a non-empty title and exactly three examples, and every name is in CORPORA.
11. Existing tests stay green; no test starts a server or calls a real model.

## Tests
One test per criterion in tests/test_multi_corpus.py. Tests of new behaviour fail before the change; say so in the decision entry.
```

## Report
```
Status: NEEDS-EYES
Verdict: NEEDS-EYES
Timing: build 88s, verify 7s

The page JavaScript (corpus selector, example chips, /search fallback) was verified only by string assertions, not in a browser.

| N | criterion | test |
|---|-----------|------|
| 1 | GET /corpora with and without corpora | test_1_corpora_endpoint |
| 2 | GET /search per corpus, no model call | test_2_search_picks_corpus_and_calls_no_model |
| 3 | page number from headings | test_3_page_number |
| 4 | search errors and limit | test_4_search_errors_and_limit |
| 5 | POST /ask with corpus, page key | test_5_ask_uses_chosen_corpus |
| 6 | app without corpora; existing tests green | test_6_without_corpora; full suite green |
| 7 | serve --corpora with titles, search, separate caches | test_7_serve_corpora |
| 8 | serve usage errors return 2 | test_8_serve_refusals |
| 9 | page strings, title without FastAPI | test_9_page_strings |
| 10 | corpus/corpora.json valid | test_10_corpora_json |
| 11 | existing tests green, no server or model | full suite: 319 passed |

Changed files: corpus/corpora.json (new), docsearch/api.py, docsearch/cli.py, docsearch/static/index.html, tests/test_multi_corpus.py (new), tests/test_api.py (one assertion), docs/DECISIONS.md (entry 016), Docs/Reports/013.md.

Test result: `uv run --with pytest --with numpy python -m pytest -q` gives 319 passed.

Deviation: the spec adds a "page" key to /ask sources, which broke the exact comparison in tests/test_api.py (test_ask_returns_answer_and_sources). I changed that one expected value to include `"page": None`. The spec allows changes to tests/test_page.py only, so please confirm.

Left to do: open the page in a browser to check the selector, example chips and the fragment fallback; the Docker packaging is for a later task.
Stats: build 88s, verify 7s

```
