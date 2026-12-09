Review: PASS

I checked the section against the spec and the repo files without running anything. All four criteria are met. I found three minor issues, none of them a reason to fail.

**Criteria**
1. **Placement.** The section sits between "Measured results" and "Limits, honestly". `test_methods_section_sits_between_results_and_limits` checks this.
2. **Numbers.**
   - The set sizes match the question counts in `eval/questions`: FastAPI 40/10/10, Docker 12/4/12, Polish act 12/4/4, Highway Code 12/4/5.
   - Every rewrite and prompt-style figure matches `rewrite-vs-baseline.md` and `qfirst-vs-classic.md`. I checked 0.956→0.694, 1.000→0.607, 0.997→0.730, 0.972→0.875, 0.979→0.985, 0.636→0.977, 0.833→0.708 and 0.917→0.833.
   - The freeze and thresholds match decision 009, and the rewrite result matches decision 031.
   - Decision 038 lists the source file for each number.
3. **Judge limit.** "Agreement between the judge and a human was not measured." appears in plain words, and the test asserts that exact sentence.
4. **Tests.** The report says the 3 new tests failed before the README edit and the suite then passed (433 passed, 1 skipped). I did not re-run them, as I'm read-only.

**Scope.** Only README.md, the new test, decisions entry 038 and the report changed. There are no edits to `docsearch/*.py`, `eval/`, `corpus/` or `docs/STATE.md`, so the do-not-touch list holds. The commands use flags that exist in `docsearch/cli.py` (`--set`, `--retriever`, `--backend`, `--gate`, `--rewrite`, `--prompt-style`, `--judge-backend`, `--judge-model`). The builder didn't run them, since they need a model.

**Nits (not blocking)**
- **Blank line.** There is no blank line before `**Negative results, kept on purpose.**`. In GitHub Markdown it will probably render as part of the "Who judges" paragraph. Add a blank line.
- **Faithfulness wording.** "Faithfulness and refusal did not change" is slightly loose for the rewrite comparison. Faithfulness moved 0.970→0.973 and 0.997→1.000. Decision 031 words it as "unchanged (F 0.97 to 1.00)", so the README matches the repo's own wording. "Essentially unchanged" would be more exact.
- **"Equal within noise".** The claim for Claude's prompt-style comparison is a judgment, not a measured fact. Docker holdout citation accuracy went 1.000→0.936 and FastAPI holdout 1.000→0.981. That is defensible, but a reader could push back.
- **Decision 038.** It refers to "prompt style, decision 030", but decision 030 is the "auto" prompt-style decision, not the comparison itself. The citation is acceptable.
