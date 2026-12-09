# Review brief for task 024
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 7a690b59a06000b3a81a57868d38415574bb654d (git diff 7a690b59a06000b3a81a57868d38415574bb654d...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-024.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md           |   8 ++++
 docs/Reports/024.md         |  20 ++++++++
 docsearch/api.py            |   8 ++--
 docsearch/cli.py            |  11 +++--
 tests/test_corpus_limits.py | 111 ++++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 152 insertions(+), 6 deletions(-)
```

## Spec
```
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
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 92s, verify 24s

| N | criterion | test |
|---|-----------|------|
| 1 | /ask and /search without limit on "uploads" use the configured limit | test_corpus_limits.py::test_1_default_limit_for_corpus; serve default 8: test_5_serve_passes_uploads_limit[extra0-8] |
| 2 | explicit limit wins over corpus_limits | test_corpus_limits.py::test_2_explicit_limit_wins |
| 3 | other corpus keeps global default 5 | test_corpus_limits.py::test_3_other_corpus_keeps_global_default |
| 4 | create_app without corpus_limits unchanged | test_corpus_limits.py::test_4_without_corpus_limits_unchanged; existing tests green |
| 5 | serve passes 8 / 6; 0 and 11 rejected with clear error | test_5_serve_passes_uploads_limit[extra0-8], [extra1-6]; test_5b_serve_rejects_bad_uploads_limit[0], [11] |
| 6 | existing tests green, no network or model | full run: 393 passed (385 + 8 new) |

Changed files: docsearch/api.py, docsearch/cli.py, tests/test_corpus_limits.py (new), docs/DECISIONS.md (entry 028), Docs/Reports/024.md.
index.html checked: it sends no limit, unchanged.

Test result: `uv run --with pytest --with numpy python -m pytest -q` -> 393 passed, 1 warning.

Left to do: nothing. The "fail before the change" statement in the decision entry follows from the tests using the new parameter and option; I did not run them against the old code.
Stats: build 92s, verify 24s

```
