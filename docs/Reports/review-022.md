Review: PASS

I read the diff and the new tests. I did not run anything, because the brief makes this review read-only. The report's "378 passed" is therefore not independently confirmed.

**Audit finding (hard, scope): `docsearch/answers.py` changed.** I judge this justified, not a violation.
- `evaluate_answers` is the function that calls `ask`/`ask_graph` for `eval-answers`. The spec requires `eval-answers` to pass the style through, so this change is needed.
- The file is not on the "Do not touch" list.
- The change is minimal: a `prompt_style` parameter, passed on only when it is not "classic".
- The spec's Scope section does not name `answers.py`. That is a spec gap, not a builder error.

**Criteria**
1. **Pass.** The classic branch is unchanged. It still assembles "Documentation fragments:", the fragments, "Question:", "Rules:" and the three rule lines. I compared the golden string in the test with the code by eye and they match. One caveat is that the golden was written by hand, as the report admits, but it agrees with the current code.
2. **Pass.** The question-first layout matches the spec point by point:
   - It opens with "Question:", then the relevance header with the "fragment 1 is the best match" wording.
   - The fragments follow in the classic format, then "Rules:" with the four lines in the specified order.
   - The refusal and language lines are the same as classic's, and the prompt ends with "Question again:".
   - The test asserts the start, both phrases, the end, the refusal and language rules, and the fragment block.
3. **Pass.** Unknown styles raise `ValueError`. Both styles share `_fragment_lines`, so the `max_chars` shortening applies to both. The test covers both styles.
4. **Pass.** `ask` takes `prompt_style` and passes it to `build_prompt`. The test checks the prompt recorded by a fake runner, for both the question-first and default cases.
5. **Pass.**
   - `ask`, `serve` and `eval-answers` accept `--prompt-style`, and the usage strings are updated.
   - An invalid value raises `ValueError` through `_prompt_style`, which the existing handling turns into usage and exit code 2. The test covers this for all three commands.
   - `eval-answers` JSON always has `prompt_style`, including "classic" by default.
6. **Pass.** `create_app(prompt_style=...)` is used by `POST /ask`, and the test covers both the style and the default.
7. **Pass, with the caveat above.** The report gives 378 passed (372 existing plus 6 new). The tests use fake runners only and never reach the network or a model.

**Other checks**
- None of the "Do not touch" files are in the diff: no `eval/`, `corpus/`, `bm25.py`, `judge.py`, `README.md`, `docs/STATE.md`, `static/index.html` or Docker files.
- The classic prompt text is untouched.
- The DECISIONS entry 026 has the context, the 11/12 versus 9/12 numbers, and the decision (option only, default unchanged, dev set versus frozen sets). It also has the consequence that a changed default needs a rerun of all baselines.
- The graph engine path (`graph.py`) passes the style through.

**Minor notes (not blocking)**
- The report says it did not run the new tests against the old code. The DECISIONS entry still claims they fail before the change. They plausibly do, since they use the new argument, option and key, but the claim was not demonstrated.
- The `style = {...} if != "classic" else {}` kwargs pattern is repeated in `api.py`, `cli.py` and `answers.py`. It exists to keep existing monkeypatched tests working, and the report explains this.
