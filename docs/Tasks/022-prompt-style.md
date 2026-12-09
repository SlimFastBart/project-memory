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