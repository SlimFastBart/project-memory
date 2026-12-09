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