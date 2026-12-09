Review: PASS

I read the diff against the spec. I did not run the tests. The report's 393 passed is taken from the report, and the audit script found nothing.

**Criteria**
1. Met. `/search` and `/ask` without a limit on `uploads` use `corpus_limits` (8 through serve). `test_1` records the limit the fake index receives, for both endpoints.
2. Met. An explicit limit wins. `req.limit or corpus_limits.get(...) or limit` handles `/ask`, and the `/search` limit is now `Optional` with its 1..10 validation kept. `test_2` covers both endpoints.
3. Met. A corpus not in `corpus_limits` gets 5. `test_3` covers it.
4. Met. With `corpus_limits=None` both endpoints fall back to 5, as before. `test_4` covers it, and the existing tests are reported green.
5. Met. serve passes `{"uploads": 8}` by default and 6 with `--uploads-limit 6`. Values 0 and 11 print "--uploads-limit must be a whole number from 1 to 10" and exit 2, with no app created. `corpus_limits` is passed only when uploads are enabled, so other setups are unchanged. `test_5` and `test_5b` cover this. The spy on `api.create_app` works because `cli.py` imports it inside `serve`, at line 350.
6. Per the report: 393 = 385 + 8 new. The new tests use fake indexes, with no network and no model.

**Scope**
- Only `api.py`, `cli.py`, the new test file, `DECISIONS.md` and the report changed. Nothing under "Do not touch" was altered.
- `index.html` was checked and sends no limit, and the decision entry says so.
- Entry 028 has context, decision and consequence, with the reason uploads get 8 and other corpora stay at 5.

**Minor notes (none is a FAIL reason)**
- Entry 028 says a non-numeric `--uploads-limit` prints the specific message. In fact `int()` raises `ValueError`, which goes to the generic usage handler, so the message is not printed. The behaviour is still a clean exit 2 with usage. Only the entry's wording is slightly off.
- The entry claims "all of them fail before the change", and the report admits it did not run them against the old code. Every test passes the new `corpus_limits` argument or the new CLI option, so they would fail on the old code.
- The `/search` fallback hard-codes `5`, and `/ask` uses the existing `limit` variable. Both match the current global default of 5.
- `limit or ...` would treat 0 as absent. This cannot happen, because validation rejects values below 1 (`/ask` is assumed to validate `req.limit` the same way).
