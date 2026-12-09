# Review brief for task 037
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 1be3229310462d793f1740ecc0f241e63eb1d5e0 (git diff 1be3229310462d793f1740ecc0f241e63eb1d5e0...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-037.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md                 |  8 ++++++
 docs/Reports/037.md               | 20 ++++++++++++++
 docsearch/api.py                  | 10 +++++--
 docsearch/cli.py                  |  4 ++-
 tests/test_serve_backend_label.py | 58 +++++++++++++++++++++++++++++++++++++++
 5 files changed, 96 insertions(+), 4 deletions(-)
```

## Spec
```
# Task 037: the page shows the model that really answered

Status: todo   Depends on: 036   Model: sonnet   Turns: 60

## Goal
Owner saw the page footer say "Model: Claude Haiku" and cost $0.0000 while the server ran with `--backend ollama --model qwen2.5:7b` and the answer came from the local model. The page must show the backend and model that produced the answer, and the model dropdown must start on the backend the server was started with.

## Scope
- docsearch/api.py: `create_app` and `backends()` choose the default option with `resolve_backend("auto", ...)`, ignoring the `--backend` and `--model` given to `serve`. Pass the serve choice into `create_app` (a new optional argument, default None = today's behaviour) and use it for the default option id and for the id the response reports in `data.model`.
- docsearch/cli.py: pass the resolved serve backend and model into `create_app`.
- docsearch/static/index.html: no change unless a test shows the label lookup is wrong; the footer must print the label of the id the server returned.
- tests/test_serve_backend_label.py (new): with injected fake `which` and `list_models`, `create_app(..., chosen=("ollama", "qwen2.5:7b"))` lists the option `ollama:qwen2.5:7b` as the default, and a question answered by the fake runner returns `model == "ollama:qwen2.5:7b"`. Without the new argument the old default stays (claude first when installed).
- docs/DECISIONS.md: next entry (context, decision, consequence).

## Do not touch
- eval/, corpus/, docs/STATE.md, Dockerfile, compose files, existing tests (only add; if an existing test must change, say why in the decision).

## Acceptance criteria
1. The new test fails before the change and passes after it.
2. `serve` without `--backend` behaves as before (existing tests green).
3. Whole suite green, no network, no model.

## Tests
Criterion 1 is the failing-first test.

## Risks
The page dropdown lets the visitor pick another backend; that choice still wins over the server default.
```

## Report
```
Status: NEEDS-EYES
Verdict: NEEDS-EYES
Timing: build 73s, verify 56s

| N | criterion | test |
|---|-----------|------|
| 1 | The new test fails before the change and passes after it | `test_037_1_serve_choice_is_the_default_option_and_the_reported_model` (passes after). Not run before the change: I edited the code first. Before the change `create_app` had no `chosen` argument, so the test would have raised TypeError. This is reasoning, not a run. |
| 2 | `serve` without `--backend` behaves as before | `test_037_2_without_the_argument_claude_is_still_first`, plus the existing suite (test_model_select, test_cli) green |
| 3 | Whole suite green, no network, no model | 477 passed, 1 skipped (`uv run --with pytest --with numpy python -m pytest -q`) |

Changed files:
- docsearch/api.py (`create_app(chosen=None)`; default option and `data.model` use it; a chosen id missing from the listing is added as an option)
- docsearch/cli.py (`serve` passes the resolved `(backend, model)` as `chosen`, except for `--runner fake` and `--no-model`)
- tests/test_serve_backend_label.py (new, 4 tests, including the dropdown choice still winning)
- docs/DECISIONS.md (entry 043)

Not changed: docsearch/static/index.html. The footer prints the label of the id the server returns. I did not check this in a browser.

Left to do: start `serve --backend ollama --model qwen2.5:7b` and look at the footer in the real page. That is why the status is NEEDS-EYES. The failing-first run was not done (see criterion 1).
Stats: build 73s, verify 56s

```
