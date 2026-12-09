# Review brief for task 032
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: b0afa322b38cfd6b918ebe2eb6dd83b6abe6298a (git diff b0afa322b38cfd6b918ebe2eb6dd83b6abe6298a...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-032.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 README.md                    | 25 +++++++++++++++++++++++++
 docs/DECISIONS.md            |  8 ++++++++
 docs/Reports/032.md          | 17 +++++++++++++++++
 tests/test_readme_methods.py | 28 ++++++++++++++++++++++++++++
 4 files changed, 78 insertions(+)
```

## Spec
```
# Task 032: README section on how the results were measured

Status: todo   Depends on: 031   Model: sonnet   Turns: 60

## Goal
A reader (a recruiter or an engineer) should see in the README how the numbers were obtained and how far they can be trusted. Documentation only; no numbers are re-measured.

## Scope
- README.md: add a section "How the results were measured" right after "Measured results". About 25 to 40 lines. Content, only from files in the repo (eval/, docs/DECISIONS.md):
  - The question sets: how many per corpus, what a main set and a control set are, that sets and thresholds were frozen before the runs (decision 009), where they live.
  - The five metrics in one sentence each: Recall@5, MRR, faithfulness, citation accuracy, refusal rate.
  - Who judges: the judge model and that it is a language model, not a human; state plainly that agreement between the judge and a human was NOT measured.
  - Negative results kept on purpose: query rewriting lowered citation accuracy and stays off (decision 031); the prompt style comparison (eval/baseline/qfirst-vs-classic.md and rewrite-vs-baseline.md) with the real numbers copied from those files.
  - How to repeat a measurement: the exact command lines from the repo (copy from the existing README or cli help; do not invent flags).
- tests/test_readme_methods.py (new): asserts the section heading exists, that README.md links or names eval/baseline/qfirst-vs-classic.md and rewrite-vs-baseline.md, and that the sentence saying judge agreement with a human was not measured is present. Fails before the change.
- docs/DECISIONS.md next entry (context: README must explain trust in its numbers; decision: a methods section with the judge limit stated; consequence: README numbers and the baseline files must stay in step).

## Do not touch
- docsearch/*.py, eval/ files, corpus/, docs/STATE.md, existing tests except exact-string ones forced by the new heading.

## Acceptance criteria
1. The section exists after "Measured results" and before "Limits, honestly".
2. Every number in it matches a number in eval/ or docs/DECISIONS.md (the builder lists the source file of each number in the decision entry).
3. The judge-vs-human limit is stated in plain words.
4. New test fails before and passes after; the whole suite stays green.

## Tests
As listed.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 71s, verify 26s

| N | criterion | test |
|---|---|---|
| 1 | Section exists after "Measured results" and before "Limits, honestly" | tests/test_readme_methods.py::test_methods_section_sits_between_results_and_limits |
| 2 | Every number matches eval/ or DECISIONS.md | no automatic test; checked by hand against eval/baseline/rewrite-vs-baseline.md, eval/baseline/qfirst-vs-classic.md and the existing README tables; sources listed in decision 038 |
| 3 | Judge-vs-human limit stated in plain words | tests/test_readme_methods.py::test_methods_states_judge_human_agreement_not_measured (also test_methods_names_both_baseline_comparison_files for the two file links) |
| 4 | New test fails before, passes after; suite green | 3 new tests failed before the README edit (3 failed); full suite after: 433 passed, 1 skipped |

Changed files: README.md, tests/test_readme_methods.py (new), docs/DECISIONS.md (entry 038), docs/Reports/032.md.

Test result: `uv run --with pytest --with numpy python -m pytest -q` gives 433 passed, 1 skipped.

Left to do: nothing required. The commands in the section were taken from the cli usage text in docsearch/cli.py, not run (they need a model). The judge is named as Claude Haiku from the baseline files; the number of judge repeats is not stated.
Stats: build 71s, verify 26s

```
