Review: PASS

I checked the diff against the spec and against the baseline JSON files. I did not run the tests; the report's 361 passed is the builder's own result.

**Numbers.** I read the top-level fields of all 12 `highway-*-highway-highway.json` and `answers-highway-*-highway-highway.json` files and compared them with every cell in the new README tables. All 32 values match after rounding to 3 decimals, and each is in the right row and column.
- **Retrieval table:** bm25 main 1.000 / 0.833, holdout 1.000 / 0.833. Hybrid main 1.000 / 1.000, holdout 1.000 / 0.875.
- **Answer tables, hybrid:** Claude main 0.970 / 0.956, Claude holdout 1.000 / 1.000, qwen main 1.000 / 0.636, qwen holdout 1.000 / 0.528. Refusal rate is 1.000 in every row.
- **Answer tables, bm25:** Claude main 0.989 / 0.989, Claude holdout 1.000 / 1.000, qwen main 1.000 / 0.909, qwen holdout 1.000 / 0.750. Refusal rate is 1.000 in every row.
- **Unanswerable counts:** every answers file has `unanswerable_questions: 5`, matching the table captions.
- **Averages:** the values are the top-level fields and nothing was averaged.

**Acceptance criteria**
1. The section "The Highway Code (Northern Ireland edition, 2020)" sits after the Polish act section, inside "Measured results". It has bm25 and hybrid rows and Claude and qwen2.5:7b rows. Pass.
2. The section has 32 decimals, above the minimum of 20. The existing decimal test covers them, and the new `test_highway_tables_have_enough_baseline_numbers` checks them too. Pass.
3. The "not in this README yet" sentence is gone. The new limits sentence contains "before any retrieval was run". Pass.
4. The report gives 361 passed (358 plus 3 new), and the tests need no network or model. I only read the new tests; they are reasonable and cover criteria 1 to 3.

**Scope.** `git diff --stat` over `eval`, `corpus` and `src` is empty, and `docs/STATE.md` is untouched. The change is limited to `README.md`, `docs/DECISIONS.md` (entry 023), `tests/test_readme.py` and the report. The qwen sentence names only the direction (less accurate citations than Claude) and points at the columns, as the spec asks. Decision 023 has context, decision and consequence, and states that the new tests fail before the change.

**Non-blocking notes**
- The limits sentence says "...not tuned afterwards, but the sets are small...". The spec's wording was "...not tuned afterwards, the sets are small...". The "but" is not in the spec; it does not change the required content.
- The builder did not run the new tests against the old README, as the report admits. The claim that they fail before the change follows from the old README having no highway section and still containing the old sentence.
