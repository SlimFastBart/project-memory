Review: PASS

Read-only review of the diff against base 1379c7e. I did not run the tests, so the "367 passed" figure comes from the report, not from me.

**Audit scope flags (tests/test_api.py, tests/test_multi_corpus.py):** both are justified. Each change is a one-line edit that adds `excerpt` and `excerpt_start` to an exact key-set assertion. The new keys required it, and criterion 7 needs the existing tests to stay green. No behaviour assertion was weakened.

**Criteria**
1. Met. `test_1_matching_middle_sentence` checks that the offset equals the length of the first block and is above 0. It also checks the "… " prefix and that the following sentence is included.
2. Met. `test_2_highway_tread_depth` loads the real highway corpus, selects the chunk containing "tread depth of at least 1.6mm", and asserts the excerpt contains "1.6mm" and does not start with "Window tints".
3. Met by the code. Text of 280 characters or fewer is returned whole. A zero score gives the start of the text at a whitespace cut with offset 0. The body never exceeds `max_chars`, so the result is at most 280 plus the two markers.
4. Met. A numbered-item regex stops a split after "3.", and "e.g." and "i.e." are skipped. The test covers the Polish synthetic text and the ustawa Page 26 chunks with the query "zmiana pasa ruchu".
5. Met. `api.py` adds the keys to both /ask sources (query is the question) and /search results. `text` is untouched, and the answer and prompt are not changed. `test_5_api_keys` checks a fake chunk and asserts `text` is unchanged.
6. Met. `innerHTML` does not occur anywhere in index.html. `appendHighlighted` uses `createElement("mark")` and `textContent`, with a minimum token length of 3 and `slice(0, 5)`. `mark` uses `var(--hl)` for the background and `var(--text)` for the colour. Search cards now highlight the full text. `lastQuestion` is set in `ask()` before `search()` runs, so it is available there. The old preview remains as the fallback when `excerpt` is missing.
7. Reported as 367 passed (361 before plus 6 new). The new tests use no network and no model.

**Do-not-touch list:** bm25.py, ask.py, eval/, corpus/, README.md and STATE.md are not in the diff. DECISIONS.md entry 024 has the context, decision and consequence the spec asked for, and says the new tests fail before the change.

**Minor notes (not fail reasons)**
- The diff changes `.fragment { margin` to `.fragment {margin` in the CSS. This is an unrelated whitespace change, harmless but untraceable to the spec.
- Highlight rendering and the dark and light colours were checked by string assertions only, not in a browser. The report says so, and it is a reasonable owner check.
- The claim that the new tests fail on the old code was not demonstrated. It is plausible, because the module and keys did not exist.
