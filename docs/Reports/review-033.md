Review: PASS

I read the brief, the diff of `docs/DECISIONS.md`, the new `tests/test_extension_points.py` and section 4 of `docs/ARCHITECTURE.md`. I did not run the tests, as the brief forbids it. The pass/fail verdict rests on reading the code against the spec.

**Criterion 1: one test per extension point.** Met.
- **(a) Model backend:** two tests.
  - `test_a_new_runner_works_through_ask_and_through_create_app` checks the answer, sources, cost, seconds and the prompt through `ask()` and through `/ask`.
  - `test_a_runner_factory_builds_the_runner_of_a_listed_model` checks `runner_factory`, `/backends`, that the factory is called only for the non-default model, and the 400 for an unknown model.
- **(b) Retriever:** `KeywordIndex` has only `search(query, limit)`. The test covers `ask()`, the call arguments, the refusal on no results, `create_app(index=...)` and the PDF page derived from the headings.
- **(c) File type:** the test adds a `.kv` type and walks it through `load_corpus`, `chunk_corpus` and `Bm25Index`. It also shows that `.kv` is not in `UPLOAD_EXTENSIONS` and that `/upload` returns 400.
- **(d) Corpus:** the test uses a second entry in `create_app(corpora=...)`. It selects it with the `corpus` field on `/ask` and `/search`, checks `/corpora`, and checks that an unknown name gives 400.
- **Label swap:** the spec's c and d are swapped relative to the page. The author followed the page and said so in the report.

**Criterion 2: no production changes.** Met. The diff touches only the new test file, `docs/DECISIONS.md` and the report. The `.kv` test uses `monkeypatch` on `corpus_files` and `read_document` for that test only. This matches "follow the page literally" for the file-type route.

**Criterion 3: corrections listed.** Met. Entry 039 says none were needed, and `docs/ARCHITECTURE.md` is untouched. I found no false statement among the routes the tests exercise.

**Criterion 4: suite green and interface reasoning.**
- The report claims 438 passed and 1 skipped.
- The tests use fake runners and injected `which` and `list_models`, so no network or model is involved.
- The report names which tests would fail if each function's interface changed. The reasoning is plausible against the code, including the point that `load_corpus` must call the patched names through module globals.

**Gaps, not failures:** the tests do not exercise the `build_retriever` / `--retriever` selection in `cli.py`, or `CORPORA` and `corpus_prefix` in `evalset.py`. They also skip the `resolve_backend` and `_make_backend_runner` parts of route (a) and the `corpus/NAME` route of page (d). The report and decision entry both state these gaps. The spec scopes the tests to `create_app` and `ask`, and covering them would need edits to `cli.py` or `evalset.py`, so I do not count this against the work. The page does not say a custom retriever can be wrapped by `HybridIndex` or `RerankedIndex`, so skipping that wrapping test is consistent with the spec's conditional.

The audit table reports no findings. The decision entry has the required context, decision and consequence.
