Review: PASS

I read the diff against the spec and the new test file. I did not run the test suite, since the brief makes this review read-only. The "358 passed" figure is from the builder's report.

**Audit finding.** The hard "scope" finding on `Dockerfile` is a false positive. The spec's Scope section names `Dockerfile` explicitly, with the CMD list change. The diff changes only the `--corpora` value in that CMD line. `docker-compose.upload.yml` has the same one-token change.

**Acceptance criteria**
1. **Registration:** `CORPORA` is `("fastapi", "docker", "ustawa", "highway")`. `corpus_prefix` returns `"<name>/"` for `ustawa` and `highway`, and `""` for `docker` and `None`. The docstring is updated. `test_1` checks all four cases.
2. **Question sets:** `test_2` loads the real `highway` set and checks 12/4/5. It checks that each main and holdout question has exactly the one expected file. It checks that pages are integers in 1..162.
3. **PDF loading:** `test_3` uses the existing `load_corpus` with prefix `highway/`. It checks one document with the right path, `## Page 132`, and the tread-depth phrase inside the page 132 section. It normalises whitespace first, which is reasonable given the line break the report notes.
4. **BM25:** `test_4` builds a BM25 index with the existing chunking and checks that "Page 132" appears in the headings of the top 5 results.
5. **`corpora.json`:** the key order is fastapi, docker, ustawa, highway. The three old entries are byte-identical. The new title and the three examples match the spec exactly.
6. **Deploy files:** both files contain `fastapi,docker,ustawa,highway`, and `test_6` checks this.
7. **Notices and README:**
   - `THIRD_PARTY_NOTICES.md` has all required content: title, impression, department, Crown copyright, OGL v3 URL, source URL, changes, and the NI-versus-GB and not-legal-advice remarks.
   - README says "four demo corpora" with the Highway Code for Northern Ireland, and adds the one sentence under "Limits, honestly". It adds no highway numbers, and the regex test confirms this.
   - The README also changes the `serve` example command to list `highway`. This is outside the literal spec but consistent with "everywhere ustawa is one".
8. **Existing tests:** the builder reports 358 passed (350 plus 8 new). The two edits to existing tests (`test_evalset.py` and `test_multi_corpus.py`) only add the highway entry, because those tests hard-coded the three corpora. I judge this necessary and minimal.

**Other checks**
- **Other "ustawa" special-cases:** grepping `docsearch/` for "ustawa" finds only `evalset.py` and the `cli.py` help string. No other place special-cases ustawa. The page-aware metrics evidently don't key on the name. The `cli.py` one-line help text change is allowed by the spec's "one-line change" clause.
- **Do-not-touch list:** nothing under `eval/questions`, `eval/baseline`, thresholds, other `corpus/` files, `LICENSE`, or `docs/STATE.md` is in the diff.
- **`docs/DECISIONS.md`:** entry 022 has context, decision and consequence. It states which tests fail before the change.
- **Project rules:** no API calls, no real model, and no private documents are added.

**Minor notes (not blocking)**
- `test_8` is nearly vacuous: it only asserts the docs load. That is acceptable, since the criterion is covered by the full suite run.
- The report admits tests 1 to 6 were not run against the old code. The "fails before" claim rests on reading, and I agree it holds: the names, files and entries did not exist before.
