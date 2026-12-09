# Review brief for task 033
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: afe94cfd3ab3c5d711245f45bd66de05f36aa00b (git diff afe94cfd3ab3c5d711245f45bd66de05f36aa00b...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-033.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md              |   8 ++
 docs/Reports/033.md            |  25 ++++++
 tests/test_extension_points.py | 169 +++++++++++++++++++++++++++++++++++++++++
 3 files changed, 202 insertions(+)
```

## Spec
```
# Task 033: prove the extension points in docs/ARCHITECTURE.md with tests

Status: todo   Depends on: 032   Model: sonnet   Turns: 60

## Goal
Section 4 of docs/ARCHITECTURE.md tells a team how to add another model backend, another retriever, another file type and another corpus. Task 031 wrote it from the code but never exercised it (its report says so). A map that was never walked is a risk for a handover. Walk each route once, in tests, with the smallest real implementation.

## Scope
- tests/test_extension_points.py (new). For EACH extension point named in section 4 of docs/ARCHITECTURE.md, one test class or test that does exactly what the page says, with a tiny real implementation written inside the test file (no model, no network, no new dependency):
  a. another model backend: a Runner (callable prompt -> ModelAnswer) used through ask() and through create_app (runner_factory or the injected runner), answer and sources come back as the page says;
  b. another retriever: a small class with only search(query, limit) -> list[Result], used through ask() and through create_app(index=...), and also wrapped by HybridIndex or RerankedIndex if the page says it can be;
  c. another corpus: a second entry in create_app(corpora=...), selected with the corpus field of /ask and /search, unknown corpus gives 400;
  d. another file type: follow the page literally in the test (for example through the function it names). If the page's route cannot work without changing code under docsearch/, do NOT change the code: correct the page in section 4 so it says what is true, and say so in the decision entry.
- If any statement in section 4 turns out to be false, fix the sentence in docs/ARCHITECTURE.md (minimal edit), keep tests/test_architecture_doc.py green.
- docs/DECISIONS.md next entry (context: handover goal and the unexercised map; decision: one test per extension point; consequence: a change that breaks an extension route fails a test, and the list of corrections made to the page, if any).

## Do not touch
- docsearch/*.py, eval/, corpus/, README.md, docs/STATE.md, existing tests.

## Acceptance criteria
1. One test per extension point a, b, c, d exists and passes.
2. Each test uses only code that already exists in docsearch/; no production file changes.
3. Every correction made to docs/ARCHITECTURE.md is listed in the decision entry (or the entry says none were needed).
4. Whole suite green; no network, no model. Say in the report which of the new tests would fail if the named function changed its interface (reasoned from the code, not run).

## Tests
As listed.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 137s, verify 29s

| N | criterion | test |
|---|-----------|------|
| 1 | One test per extension point a, b, c, d exists and passes | a: `test_a_new_runner_works_through_ask_and_through_create_app`, `test_a_runner_factory_builds_the_runner_of_a_listed_model`; b: `test_b_search_only_class_works_through_ask_and_create_app`; c (file type, page label (c)): `test_c_new_file_type_through_corpus_files_and_read_document`; d (corpus, page label (d)): `test_d_second_corpus_selected_by_name_and_unknown_is_400` |
| 2 | Only existing docsearch code; no production change | Evidence: the only files changed are tests/test_extension_points.py (new), docs/DECISIONS.md (entry 039) and this report. The file-type test replaces `corpus_files` and `read_document` with monkeypatch for the test only. |
| 3 | Corrections to ARCHITECTURE.md listed in the decision entry | Decision 039 says none were needed. Every statement exercised was true. |
| 4 | Whole suite green, no network, no model; interface-change reasoning | `uv run --with pytest --with numpy python -m pytest -q`: 438 passed, 1 skipped. Runners are fakes, `which` and `list_models` are injected. Reasoning below. |

Changed files: tests/test_extension_points.py (new), docs/DECISIONS.md (entry 039), Docs/Reports/033.md.

Note on labels: the spec calls the corpus "c" and the file type "d". The page has them the other way round (file type is (c), corpus is (d)). The tests are named after the page.

Which new test fails if the named function changed its interface (reasoned from the code, not run):
- `ask(question, index, runner, limit, ...)` or `Runner = Callable[[str], ModelAnswer]` or `Reply` fields: both (a) tests (a) via `create_app`, and the (b) test. A runner needing more arguments would break all three.
- `index.search(query, limit)` positional call or `Result`/`Chunk` fields (`doc_path`, `headings`): the (b) test, and the (a) and (d) tests through `/search` and `/ask`.
- `create_app(runner_factory=, which=, list_models=, corpora=)` and `resolve_backend`/`backends`: the second (a) test (it reads `/backends` and checks that the factory is called only for the non-default model) and the (d) test.
- `corpus_files(root)`, `read_document(root, file, prefix)`, `load_corpus` calling them by module name, `Document(path, title, text)`: the (c) test. If `load_corpus` stopped calling them through module globals, the patch would have no effect and the test would fail.
- `chunk_corpus` splitting on `##`: the (c) test (checks the heading chains). `UPLOAD_EXTENSIONS` (api.py) and `/upload`: the (c) test.
- `pick`, the `corpus` field and the 400 for an unknown corpus: the (d) test.

What is left: the `build_retriever` / `--retriever` selection in `cli.py` and `CORPORA` / `corpus_prefix` in `evalset.py` are not exercised by this test (they require editing those files). The page does not say a custom retriever can be wrapped by HybridIndex or RerankedIndex, so no test covers that.
Stats: build 137s, verify 29s

```
