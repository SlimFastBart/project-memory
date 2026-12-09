Review: PASS

I read the full diff against the spec. I did not run the tests, because the brief makes this review read-only. The pass/fail below rests on reading the code and tests, plus the report's 372 passed.

**Criteria**
1. **English `query_terms`: met.** The function splits raw words with `\w+` on the lowercased query and keeps those of 3 or more characters. It tests stopwords on the raw word, then stems with `tokenize`. The fallback is `kept or raw`, and `dict.fromkeys` keeps query order and removes duplicates. `"a the of"` gives `["the"]` and `""` gives `[]`. `test_7` covers all three cases.
2. **Polish stems: met.** `co` is in STOPWORDS and `przed` is not. `test_8` checks the four stems and the absence of `co`.
3. **Highway page 132 excerpt: met.** `best_excerpt` now scores with `set(query_terms(query))`, and the splitting, offsets, markers and `max_chars` code is untouched. `test_9` asserts `1.6mm` plus at least two of tread, depth and tyre in the excerpt.
4. **`terms` in the API: met.** `"terms"` is added at the top level of `/search` (next to `query`) and of `/ask`, and the other keys are unchanged. `test_10` covers both endpoints, and `test_api.py` pins the full `/ask` key set.
5. **Page source: met.**
   - **Highlight:** it uses `data.terms` and `startsWith`, with a `word.length >= 3` check. Without `terms` it falls back to the old rule minus the ten listed filler words.
   - **Marks:** they are still built with `createElement("mark")`, and there is no `innerHTML`.
   - **Search-only cards:** they show the highlighted excerpt, then a `<details>` with the summary "Show the whole fragment" holding the full highlighted text. Without `excerpt` they show the full text as before.
   - **Unchanged:** the path, page and heading lines are as they were.
   - **Tests:** `test_11` checks these strings, and the old `test_6` strings (`appendHighlighted(fp, s.text`, `slice(0, 5)`) are still present.
6. **Existing tests and no network or model: met per the report** (372 passed, 367 plus 5 new). The tests use fake runners.

**Scope and rules**
- **Do not touch:** none of the listed files (`bm25.py`, `ask.py`, `eval/`, `corpus/` and so on) is in the diff.
- **Stopword lists:** both match the spec. The Polish list lacks only the duplicate `ze` and `który`.
- **Decision entry:** entry 025 has context, decision and consequence. The number is right, since the file already had two entries numbered 021.
- **`tests/test_api.py` edit:** it is outside the listed scope, but the one added line is forced by criterion 4, and the report discloses it.
- **Audit:** the scripted audit reported no findings.

**Minor notes (not blocking)**
- Decision 025 says the new tests fail before the change, but the report admits this was reasoned from the code and not run against the old code. The claim is plausible, since `query_terms` did not exist and `test_7` through `test_11` all depend on new behaviour.
- `tests/test_excerpt.py` imports `tokenize` from `docsearch.bm25` on a separate line instead of merging it with the existing `docsearch.bm25` import. This is cosmetic.
- `_words` in `excerpt.py` may now be unused. I did not check, and the spec says to leave other behaviour alone.

**Open for the owner:** look at the search-only cards and the highlight in a real browser. The page is only tested by string assertions, and the report says so.
