# Review brief for task 022
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 8a873463d89ffb6d25b11b99919c1e0e7070abd1 (git diff 8a873463d89ffb6d25b11b99919c1e0e7070abd1...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-022.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| hard | scope | docsearch/answers.py changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
## Diff stat
```
 docs/DECISIONS.md          |   8 +++
 docs/Reports/022.md        |  25 ++++++++
 docsearch/answers.py       |   4 +-
 docsearch/api.py           |   4 +-
 docsearch/ask.py           |  42 +++++++++++--
 docsearch/cli.py           |  30 ++++++++--
 docsearch/graph.py         |  19 ++++--
 tests/test_prompt_style.py | 145 +++++++++++++++++++++++++++++++++++++++++++++
 8 files changed, 262 insertions(+), 15 deletions(-)
```

## Spec
```
# Task 022: selectable prompt style "question-first" for better citations

Status: todo   Depends on: 021   Model: sonnet   Turns: 70

## Goal
qwen2.5:7b answers correctly but cites the wrong fragment number (citation accuracy 0.64 on the Highway Code with hybrid retrieval). A prompt experiment on a separate development set of 12 Highway Code questions (not the frozen question files) gave 11 of 12 exact citations for qwen with a "question-first" prompt against 9 of 12 for the current prompt. This task makes that prompt available as an option, WITHOUT changing the default. The owner will measure both styles on the frozen sets and decide the default afterwards.

## Scope
- docsearch/ask.py: build_prompt gets a new keyword argument style: str = "classic". Style "classic" must return exactly the same string as today for the same inputs (a test pins this by comparing with a golden copy of the current output for a fixed example). Style "question-first" returns this layout (use the same fragment header lines "[i] doc_path | headings" and the same shortening by max_chars as today):
  1. line "Question: <question>", blank line;
  2. line "Documentation fragments (numbered in order of relevance; fragment 1 is the best match):", blank line;
  3. the fragments exactly as in classic (header line, text, blank line);
  4. line "Rules:" followed by these four lines, in this order:
     "- Answer only from the fragments above."
     "- When the fragments do contain the answer, write the answer as full sentences in your own words. After each sentence put the number of the fragment it comes from in square brackets, like [2]. Never reply with only numbers."
     "- Copy the number from the line that starts the fragment you used, not from anywhere else. Do not cite a fragment that does not contain the facts of your sentence."
     then the two lines that classic has for refusal and language (the NO_ANSWER / REFUSAL rule line and "- Answer in the language of the question.");
  5. a final line "Question again: <question>".
  Unknown style names raise ValueError.
- ask() and every caller that builds the prompt (docsearch/ask.py ask, the engine paths in docsearch/graph*.py if they call build_prompt, docsearch/api.py create_app, docsearch/cli.py ask, serve and eval-answers) pass the style through. New option `--prompt-style classic|question-first` for the CLI commands ask, serve and eval-answers (default classic); an invalid value prints the usage and returns 2. create_app gets prompt_style: str = "classic". The trace/metrics output is unchanged.
- eval-answers: the result JSON gets a new key "prompt_style" (string). Existing keys unchanged. The output file naming stays as it is (the caller chooses --out).
- tests/test_prompt_style.py (new).
- docs/DECISIONS.md next entry (context and the experiment numbers above; decision: option only, default unchanged, the experiment set was a development set of 12 questions and the frozen sets are used for the decision; consequence: the default may change in a later task after the owner's measurement; a changed default needs a rerun of all baselines).

## Do not touch
- eval/ (any file), corpus/, bm25.py, judge.py, README.md, docs/STATE.md, static/index.html, Dockerfile, compose files, the classic prompt text.

## Acceptance criteria
1. build_prompt(q, results) and build_prompt(q, results, style="classic") are identical, and equal to a golden string stored in the test (written from the current implementation before the change; show the golden in the test file).
2. build_prompt(..., style="question-first") starts with "Question: ", contains the "fragment 1 is the best match" line, contains the "Copy the number from the line that starts the fragment you used" line, ends with "Question again: <question>", contains the refusal rule and the language rule, and contains every fragment header line.
3. Unknown style raises ValueError; max_chars shortening applies in both styles.
4. ask(..., prompt_style="question-first") with a fake runner passes the question-first prompt to the runner (the fake records the prompt); the default passes the classic one.
5. serve/ask/eval-answers accept --prompt-style; an invalid value prints usage and returns 2 (use the existing injected runner / uvicorn capture patterns); eval-answers output JSON contains "prompt_style".
6. create_app(prompt_style="question-first") uses it for POST /ask (fake runner records the prompt).
7. Existing tests stay green (372 plus new); no network, no model.

## Tests
One test per criterion. Tests of new behaviour fail before the change; say so in the decision entry.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 131s, verify 25s

| N | criterion | test |
|---|-----------|------|
| 1 | classic default and style="classic" equal the golden string | test_1_classic_default_equals_golden |
| 2 | question-first layout (start, best-match line, copy-number line, final "Question again", refusal and language rules, fragment headers) | test_2_question_first_layout |
| 3 | unknown style raises ValueError; max_chars applies in both styles | test_3_unknown_style_and_max_chars |
| 4 | ask passes prompt_style to the runner; default is classic | test_4_ask_passes_style_to_runner |
| 5 | ask/serve/eval-answers accept --prompt-style; invalid gives usage and 2; eval JSON has "prompt_style" | test_5_cli_option |
| 6 | create_app(prompt_style=...) used by POST /ask | test_6_create_app_prompt_style |
| 7 | existing tests green, no network or model | full run: 378 passed (372 + 6 new) |

Changed files: docsearch/ask.py, docsearch/graph.py, docsearch/answers.py, docsearch/api.py, docsearch/cli.py, tests/test_prompt_style.py (new), docs/DECISIONS.md (entry 026), Docs/Reports/022.md.

Test result: `uv run --with pytest --with numpy python -m pytest -q` gave 378 passed.

Notes:
- Callers pass prompt_style only when it is not "classic", so existing tests that monkeypatch ask/evaluate_answers with fixed signatures stay unchanged.
- I did not run the new tests against the old code to see them fail; the shell refuses other commands. The decision entry says they fail before the change because the style argument, option and key did not exist.
- The golden string was written by hand from the old build_prompt code, not captured by running it.

Left to do: the owner measures both styles on the frozen sets and decides the default (a changed default needs all baselines rerun).
Stats: build 131s, verify 25s

```
