# Review brief for task 010
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 3b0d2f1b6401245de64b5319c792bccabf1bc400 (git diff 3b0d2f1b6401245de64b5319c792bccabf1bc400...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-010.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| hard | scope | tests/test_bm25.py changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
## Diff stat
```
 docs/DECISIONS.md           | 10 +++++++++-
 docs/Reports/010.md         | 35 +++++++++++++++++++++++++++++++++++
 docs/STATE.md               |  2 +-
 docsearch/bm25.py           |  5 +++--
 tests/test_bm25.py          |  4 ++--
 tests/test_bm25_tokenize.py | 36 ++++++++++++++++++++++++++++++++++++
 6 files changed, 86 insertions(+), 6 deletions(-)
```

## Spec
```
# Task 010: BM25 tokenizer that reads non-English text

Status: todo   Depends on: 009   Model: sonnet   Turns: 60

## Goal
Phase 2 gate: Recall@5 on the Polish corpus ustawa (frozen threshold 0.90) is not met. Cause found by measuring: docsearch/bm25.py tokenizes with the pattern [a-z0-9_]+, so every Polish letter (a with ogonek, c with acute, e with ogonek, l with stroke, n with acute, o with acute, s with acute, z with acute, z with dot) cuts a word into fragments, and inflected forms never match. Make the BM25 tokenizer Unicode-aware and add light prefix stemming, so inflected forms of the same word share a token.

## Scope
- docsearch/bm25.py: the module pattern _TOKEN becomes r"\w+" (Unicode letters, digits, underscore). tokenize(text) lowercases, finds tokens with _TOKEN and then cuts every token longer than 6 characters to its first 6 characters (constant STEM_LENGTH = 6). Tokens of 6 characters or fewer stay unchanged. Bm25Index and everything else in the file keep their signatures; Bm25Index builds its term counts and queries through tokenize as before.
- tests/test_bm25_tokenize.py (new).
- docs/DECISIONS.md: append the next entry (context: ustawa Recall@5 below the frozen 0.90, ASCII-only tokenizer; decision: Unicode tokens and 6-character prefix stemming for all corpora; consequence: baselines must be re-measured, English corpora are expected to be unchanged or slightly better, the stem length was chosen after seeing the ustawa and English question sets, so it is a tuned value). docs/STATE.md: update the last session line.

## Do not touch
- eval/questions/*.json (frozen), eval/baseline/, eval/thresholds.json and the other threshold files, docsearch/chunking.py, docsearch/vectors.py, docsearch/hybrid.py, the prompt rules, the judge, the Ollama runner.

## Acceptance criteria
1. tokenize("Prędkość samochodu") returns ["prędko", "samoch"] (lowercase, Polish letters kept, cut to 6 characters).
2. tokenize("prędkości") and tokenize("prędkością") both return ["prędko"]: two inflected forms give the same token.
3. tokenize("km/h 50 api_v2") returns ["km", "h", "50", "api_v2"]: short tokens stay unchanged, digits and underscore are kept.
4. tokenize("") returns [].
5. A Bm25Index over two chunks, one with the text "Dopuszczalna prędkość pojazdu wynosi 50 km/h" and one with "Kierujący musi zachować ostrożność", ranks the first chunk first for the query "prędkością pojazdu" (the query uses another inflected form than the text).
6. A Bm25Index over English chunks still finds an exact word: a chunk with "install the package with pip" is first for the query "pip".
7. Existing tests stay green. Tests that fail only because they assert the old tokenization must be updated and each such change named in the decision entry; do not weaken any other test. No test starts a server, opens a connection or calls a real model.

## Tests
One test per criterion in tests/test_bm25_tokenize.py. The tests must fail before the change (criteria 1, 2 and 5 fail with the old tokenizer) and pass after it.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 61s, verify 7s

| N | criterion | test |
|---|-----------|------|
| 1 | "Prędkość samochodu" gives ["prędko", "samoch"] | tests/test_bm25_tokenize.py::test_polish_letters_kept_and_long_tokens_cut |
| 2 | "prędkości" and "prędkością" give ["prędko"] | tests/test_bm25_tokenize.py::test_inflected_forms_share_a_token |
| 3 | Short tokens, digits and underscore are kept | tests/test_bm25_tokenize.py::test_short_tokens_digits_and_underscore_unchanged |
| 4 | Empty text gives [] | tests/test_bm25_tokenize.py::test_empty_text |
| 5 | A query in another inflected form ranks the right chunk first | tests/test_bm25_tokenize.py::test_query_in_another_inflected_form_ranks_first |
| 6 | An exact English word is still found | tests/test_bm25_tokenize.py::test_english_exact_word_still_found |
| 7 | Existing tests stay green; no server, connection or model in tests | full suite: 286 passed; the new tests use only in-memory chunks |

## Changed files
- docsearch/bm25.py
- tests/test_bm25_tokenize.py (new)
- tests/test_bm25.py (test_tokenize: "world_1" is now "world_", named in decision 013)
- docs/DECISIONS.md (decision 013)
- docs/STATE.md
- docs/Reports/010.md

## Test result
`uv run --with pytest --with numpy python -m pytest -q`
- New tests, old tokenizer: 3 failed (criteria 1, 2, 5), 283 passed.
- New tokenizer, before updating test_tokenize: 1 failed (test_tokenize), 285 passed.
- Final: 286 passed, 1 warning (Starlette deprecation).

## Note on criterion 5
The specification says criterion 5 fails with the old tokenizer. The ranking it describes does not: "pojazdu" matches exactly and the word fragments match too, so the first chunk already ranks first. The test therefore also asserts that every query token occurs in the first chunk's text. That added assertion is what failed before the change.

## Left to do
- Measure ustawa Recall@5 against the frozen 0.90. It was not measured here, so this task does not show that the gate is met.
- Re-measure the FastAPI and Docker baselines. "Unchanged or slightly better" is an expectation, not a measurement.
Stats: build 61s, verify 7s

```
