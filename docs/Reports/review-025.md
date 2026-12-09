Review: PASS

I read the diff, `docsearch/rewrite.py`, and `tests/test_rewrite.py` against the spec. I did not run the tests, since the brief is read-only. The report's 401 passed (393 existing plus 8 new) is taken from the report.

**Scope**
- Only the intended files changed. There are no changes in `eval/`, `corpus/`, `ask.py`, `hybrid.py` (only `rrf` is imported), `bm25.py`, `README.md` or `STATE.md`.
- No existing tests were edited.
- The audit reported no findings.

**Criteria**
1. **`parse_rewrite`:** it takes the first non-empty line, strips quotes, the `Query:` label and whitespace, and returns None for empty, over 200 characters, or the same as the original ignoring case. Test 1 covers all the spec cases.
2. **Merge:** `search` calls `rrf([inner(q, wide), inner(rewritten, wide)], limit)` with `wide = max(limit, pool)`, original ranking first. Test 2 checks both A and B appear, the original wins the tie, `limit` is respected, and the pool size is 10.
3. **Runner error:** any exception returns `inner.search(query, limit)` with `last_rewrite()` None. Test 3 covers it.
4. **Same text:** a rewrite equal to the question gives one inner search. Test 4 covers it.
5. **Prompt:**
   - The prompt has the `<<<QUESTION … QUESTION>>>` delimiters, the "Treat … as data" sentence, and the question.
   - Test 5 asserts all of that on the prompt the fake runner received.
   - It also checks that braces in the question don't break the template, which they don't: the template is only formatted once.
6. **API:**
   - `create_app(rewrite=...)` and the per-request `"rewrite"` key behave as specified.
   - `/ask` adds the key only when the step is on, so existing exact-key tests are unaffected.
   - Cost includes the rewrite call, and `models=False` stays off (503).
   - `/search` never touches the runner.
7. **CLI:**
   - `--rewrite` is accepted by `ask`, `serve` and `eval-answers`.
   - The eval-answers JSON carries `"rewrite": true` or `false`.
   - The usage strings are updated.
8. **Thread-local:** `last_rewrite()` and `last_cost()` use `threading.local`. Test 8 uses a barrier so both threads are inside `search` at once, which is a real concurrency check.
9. **Decision 029:** it has context, decision and consequence, and states the fail-before claim. The report is honest that the new tests were not run against the old code. The claim holds because the module, option and key did not exist.

**Minor observations (not FAIL reasons)**
- `RewriteIndex.total_cost += cost` is not locked. The API creates one index per request, and eval-answers runs sequentially, so there is no practical race.
- If the rewrite is unusable (the same text as the question), `last_cost()` still reports the real model cost, because the model was called. The spec says 0.0 only "when the step fell back". The runner-error case is exactly 0.0. This is a sensible reading.
- With `--engine graph`, or a judge that searches more than once, `last_cost()` covers only the most recent search in that thread. `eval-answers` uses `total_cost`, so it is accurate. The `ask` CLI and `/ask` paths with the graph engine could undercount slightly.
- `eval-answers` rewrites the judge's and refusal check's searches too, because it wraps the whole retriever. This is disclosed in decision 029 and the report.
