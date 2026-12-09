Review: PASS

**What I checked.** I read the diff against base 1be3229 (`docsearch/api.py`, `docsearch/cli.py`, the new test file, `docs/DECISIONS.md`). I ran no code and did not run the suite. The report's 477 passed, 1 skipped is taken as reported.

**Scope and do-not-touch**
- Only `api.py`, `cli.py`, the new test file, `DECISIONS.md` and `Reports/037.md` changed.
- `eval/`, `corpus/`, `STATE.md`, `index.html`, Docker/compose files and existing tests are untouched.
- The spec allows `index.html` to stay unchanged, and it did.

**Code**
- `create_app` gains `chosen: tuple[str, str | None] | None = None`.
- Inside `backends()`, `chosen or resolve_backend("auto", ...)` gives the default id. When the id is missing from the listed options it is appended, so the dropdown can show it. With `chosen=None` the old path is unchanged.
- The local variable that used to be called `chosen` in `backends()` is now `default_id`. The `/ask` handler has its own local `chosen` (the corpus index), but `backends()` still reads the outer `create_app` parameter, so there is no shadowing bug.
- `/ask` reports `model_id = req.model if req.model is not None else default`. A visitor's dropdown pick therefore still wins, and the serve runner is reused only when the id equals the default. This matches the risk noted in the spec.
- In `cli.py`, `serve_choice = (backend, model)` is set only on the real-backend path. It stays `None` for `--no-model` and `--runner fake`, so those keep the old behaviour. `serve` without `--backend` resolves "auto" through `_resolve_model` to the same choice as before, which meets criterion 2.

**Tests**
- Test 037_1 checks the default option, that the option is listed, and `model == "ollama:qwen2.5:7b"` using a fake `which`, fake `list_models` and fake runner. This is the spec's required test.
- 037_2 checks that the old default (claude first) holds without the argument.
- 037_3 checks that the visitor's choice still wins.
- 037_4 checks that a chosen model missing from the listing is still offered.
- No real model or network is used.

**Criteria**
1. Met by reasoning, but not demonstrated. The test was not run before the change, because the builder edited the code first. Without the `chosen` argument the call raises `TypeError`, so it would fail, and the report says plainly that this is reasoning and not a run. I accept it.
2. Met. `test_037_2` covers it, and the report says the existing `test_model_select` and `test_cli` pass.
3. Met per the report: 477 passed, 1 skipped, with no network or model.

**Decision entry.** Entry 043 has context, decision and consequence, and says no existing test was changed. The context also says the cost showed $0.0000, which fits a local model.

**Left for the owner (open, not a FAIL reason).** Run `serve --backend ollama --model qwen2.5:7b` and look at the real page footer. The report marks this NEEDS-EYES.

**Minor note, not blocking.** When `chosen` is given but no options exist (no claude on the path and no ollama models listed), `backends()` returns `[], None`. In that case `data.model` would not report the serve choice. The runner is still the serve runner, and this combination is unlikely because the serve choice was just resolved.
