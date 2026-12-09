# Review brief for task 026
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 8bcd1a36862d84e53a72503b0aa216af09d847a4 (git diff 8bcd1a36862d84e53a72503b0aa216af09d847a4...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-026.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md         |   8 ++++
 docs/Reports/026.md       |  20 ++++++++
 docsearch/api.py          |  13 +++++-
 docsearch/cli.py          |  17 +++++--
 tests/test_prompt_auto.py | 114 ++++++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 166 insertions(+), 6 deletions(-)
```

## Spec
```
# Task 026: prompt style "auto" for the page and serve

Status: todo   Depends on: 025   Model: sonnet   Turns: 60

## Goal
The measurement in eval/baseline/qfirst-vs-classic.md (16 runs, frozen sets) shows: for Claude the two prompt styles are equal within noise (differences of 0.01 to 0.06 in both directions); for the local qwen2.5:7b the question-first style raises citation accuracy a lot on Highway Code (0.636 -> 0.977 main, 0.528 -> 1.000 holdout) and on the Polish act (0.033 -> 0.250 main, still poor), is flat on FastAPI, and is mixed on Docker (main 0.737 -> 0.890, holdout 0.833 -> 0.708, unanswerable refusal 0.917 -> 0.833 on both sets). So a per-model default is justified for the live page, while the eval baselines (all measured with classic) stay untouched.

## Scope
- docsearch/ask.py is NOT changed. In docsearch/api.py add `resolve_prompt_style(style: str, model_id: str) -> str`: "classic" and "question-first" return themselves; "auto" returns "question-first" when the model id starts with "ollama:" and "classic" otherwise (Claude, default, unknown).
- docsearch/api.py: create_app accepts prompt_style in {"classic","question-first","auto"} (today's two values still work); the style handed to the ask function is resolved per request from the model id actually used (the request's model, else the default backend).
- docsearch/cli.py: `serve --prompt-style` accepts "auto" and its DEFAULT becomes "auto". `ask` and `eval-answers` keep "classic" as default and also accept "auto" (eval-answers records the RESOLVED style in its JSON "prompt_style", never the string "auto"). Help text for the option says what auto does.
- docs/DECISIONS.md next entry: context (the numbers above, name the file), decision (auto for serve only, resolved per model; eval and ask defaults unchanged), consequence (README tables describe classic and stay valid; the page shows question-first answers for local models, whose Docker unanswerable refusal fell by one question in twelve; to be re-measured when a larger question set exists).
- tests/test_prompt_auto.py (new).

## Do not touch
- eval/ (no baseline re-run), corpus/, ask.py, bm25.py, hybrid.py, chunking.py, judge.py, README.md, docs/STATE.md, Dockerfile, compose files, existing tests except one-line additions that exact-key assertions force.

## Acceptance criteria
1. resolve_prompt_style: auto+"ollama:qwen2.5:7b" -> question-first; auto+"claude:haiku" -> classic; auto+"claude:default" -> classic; explicit styles unchanged; an unknown style raises ValueError.
2. /ask with app prompt_style auto and request model ollama:... hands "question-first" to the ask function; with claude:haiku hands "classic"; with no model in the request the default backend decides.
3. serve with no --prompt-style builds the app with "auto"; ask and eval-answers without the option still use "classic".
4. eval-answers --prompt-style auto with --backend ollama writes "prompt_style": "question-first" into its JSON; with --backend claude "classic".
5. Existing tests stay green (current count plus new); no network, no real model.

## Tests
One test per criterion; tests of new behaviour fail before the change; say so in the decision entry.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 86s, verify 23s

| N | criterion | test |
|---|-----------|------|
| 1 | resolve_prompt_style: auto+ollama -> question-first, auto+claude -> classic, explicit unchanged, unknown raises ValueError | tests/test_prompt_auto.py::test_1_resolve_prompt_style |
| 2 | /ask resolves per request model (ollama -> question-first, claude:haiku -> classic, no model -> default backend) | tests/test_prompt_auto.py::test_2_ask_endpoint_resolves_per_model |
| 3 | serve default builds the app with "auto"; ask and eval-answers default stay classic | tests/test_prompt_auto.py::test_3_cli_defaults |
| 4 | eval-answers --prompt-style auto writes the resolved style (ollama -> question-first, claude -> classic) | tests/test_prompt_auto.py::test_4_eval_answers_records_resolved_style |
| 5 | existing tests stay green, no network, no real model | full run: 405 passed (401 before + 4 new) |

Changed files: docsearch/api.py, docsearch/cli.py, docs/DECISIONS.md (entry 030), tests/test_prompt_auto.py (new), Docs/Reports/026.md.

Test result: `uv run --with pytest --with numpy python -m pytest -q` -> 405 passed, 1 warning (httpx deprecation, unrelated).

Not run: the new tests were not run against the old code to confirm they fail before the change (they cannot pass without the new function, option value and default).

Left to do: re-measure when a larger question set exists (see decision 030).
Stats: build 86s, verify 23s

```
