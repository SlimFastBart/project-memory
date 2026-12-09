# Task 024: uploads answer from more fragments by default

Status: todo   Depends on: 023   Model: sonnet   Turns: 60

## Goal
Real-world test with the 268-page Irish "Rules of the Road" PDF uploaded through the page, hybrid retrieval, Claude Haiku, 16 questions. With the default of 5 fragments, two questions were wrongly refused although the answer was in the PDF: "How far should I stay behind the car in front of me?" (answer on the "two-second rule" page, ranked 6th by retrieval) and a paraphrase "How fast am I allowed to go on a highway?" (document says "motorway"). With 8 fragments both are answered correctly with citations. Large uploaded documents need a wider default window than the small demo corpora whose frozen baselines use 5.

## Scope
- docsearch/api.py: create_app gets an optional parameter `corpus_limits: dict[str, int] | None = None` (corpus name -> default number of fragments). For /ask and /search the effective limit is: the request's explicit limit if given, else corpus_limits.get(corpus), else the global default. Nothing else changes; without the parameter behaviour is identical to today. Keep the existing validation (1..10).
- docsearch/cli.py: when serve is started with --uploads-dir, pass corpus_limits={"uploads": 8}. Add option `--uploads-limit N` (default 8, 1..10) to change it. The other corpora keep the global default.
- docsearch/static/index.html: no change needed unless the page sends a limit itself; if it sends a fixed limit, it must stop sending one so the server default applies. Check and say in the decision entry what you found.
- tests/test_corpus_limits.py (new): fake index that records the limit it was called with.
- docs/DECISIONS.md next entry: context (the Irish PDF measurement above), decision (per-corpus default, uploads 8, others unchanged because the frozen baselines in eval/ were measured at 5), consequence (a larger prompt for uploads; still no re-run of baselines needed because eval does not use the server).

## Do not touch
- eval/, corpus/, bm25.py, chunking.py, ask.py, judge.py, README.md, docs/STATE.md, Dockerfile, compose files, existing test files except one-line additions that exact-key assertions force.

## Acceptance criteria
1. /ask and /search without limit on corpus "uploads" call the index with the configured limit (8 by default through serve; the value from corpus_limits in create_app).
2. An explicit limit in the request wins over corpus_limits.
3. Another corpus (not in corpus_limits) still uses the global default (5).
4. create_app without corpus_limits behaves exactly as before (existing tests green).
5. serve --uploads-dir DIR passes 8; --uploads-limit 6 passes 6; --uploads-limit 0 or 11 is rejected with a clear error.
6. Existing tests stay green (385 plus new); no network, no model.

## Tests
One test per criterion; tests of new behaviour fail before the change; say so in the decision entry.