Review: PASS

The code meets all five criteria and stays inside the scope. I did not run the tests; I read the diff and the surrounding code.

**Criteria**
1. `resolve_prompt_style` (`docsearch/api.py:57`) behaves as specified. `auto` returns question-first for ids starting with `ollama:` and classic otherwise. Explicit styles return themselves, and anything else raises `ValueError`. `test_1` covers each case.
2. `/ask` resolves the style per request from `model_id` (`api.py:291`). That is the request's model, else the default backend. `create_app` also validates `prompt_style` up front, so a bad value raises `ValueError` at construction. `test_2` covers an ollama model, `claude:haiku`, no model with claude as the default, and no model with ollama as the default.
3. The `serve` default is now `"auto"` (`cli.py:259`). `ask` and `eval-answers` keep `classic` as their default and accept `auto`. `test_3` checks the style passed to `create_app` and the prompts the `ask` runner saw.
4. `eval-answers` and `ask` resolve the style after `_resolve_model`, so the backend is already concrete when it is used. The JSON therefore holds the resolved style, never `"auto"`. `test_4` checks both ollama and claude.
5. The report gives 405 passed (401 before plus 4 new), and the tests use fake runners and no network. The diff changes no existing tests.

**Scope and rules**
- `ask.py`, `eval/`, `corpus/` and the README are untouched.
- DECISIONS entry 030 has context (it names `eval/baseline/qfirst-vs-classic.md`), decision and consequence. It covers the one-in-twelve Docker refusal drop and the re-measure note.
- The help text for `--prompt-style` says what auto does.
- There is one test per criterion.

**Minor notes (not failures)**
- The "tests fail before the change" claim in entry 030 was not checked by running the tests against the old code. The report says so. The claim is plausible: the new function, the `auto` value and the `serve` default are all new.
- `resolve_prompt_style` is imported inside the function in `cli.py`, in two places. It is slightly awkward but harmless.
- `serve` usage lists `auto` first, while `ask` and `eval-answers` list it last. This is cosmetic.
