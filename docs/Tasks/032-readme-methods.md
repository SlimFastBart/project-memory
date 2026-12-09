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