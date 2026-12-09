# Review brief for task 003
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 474121dc4f83174db8452cbf86289235d3e69b6a (git diff 474121dc4f83174db8452cbf86289235d3e69b6a...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-003.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md           |  11 +++-
 docs/Reports/003.md         |  43 ++++++++++++++
 docs/STATE.md               |   2 +-
 docsearch/answers.py        |  13 ++++-
 docsearch/cli.py            |   4 ++
 docsearch/judge.py          |  11 +++-
 tests/test_judge_failure.py | 133 ++++++++++++++++++++++++++++++++++++++++++++
 7 files changed, 211 insertions(+), 6 deletions(-)
```

## Spec
```
# Task 003: a judge failure is "not judged", and the judge cost is counted

Status: todo   Depends on: 002   Model: sonnet   Turns: 50

## Goal
First local-model run (answers from qwen2.5:7b, judge Claude, 10 control questions) showed two defects in the answer evaluation. In docsearch/judge.py, when all repeats of the judge give no parsable JSON, judge() returns faithfulness 0.0 and no citation accuracy, so a judge failure counts as an unfaithful answer (4 of 10 questions scored 0 although the answers were correct and cited). And docsearch/answers.py reports cost per question from the answering model only, so the judge cost is missing. A measured result must not hide either.

## Scope
- docsearch/judge.py: JudgeResult gets a field judged (True when at least one repeat was parsed, False otherwise) and a field cost_usd (sum of the judge runner costs of all repeats, failed ones included). When nothing was parsed, faithfulness is 0.0 as before but judged is False.
- docsearch/answers.py: AnswerRow gets judged (bool, True for refusals, which need no judge) and judge_cost_usd. AnswerReport gets unjudged (count of rows with judged False) and judge_cost_usd_per_question. faithfulness and citation_accuracy are averaged only over judged, non-refused rows. cost_usd_per_question stays the answering model cost.
- docsearch/cli.py: eval-answers prints the unjudged count and the judge cost per question next to the existing lines, and writes them to the --out JSON; with --gate the run fails when unjudged is greater than 0 (an unmeasured result cannot pass); the message says how many questions were not judged.
- tests: fake runners only (a runner returning garbage text, one returning valid JSON, with a cost_usd value); one test per criterion; each new test must fail on the old code.
- docs/DECISIONS.md: append the next entry (context, decision, consequence); docs/STATE.md: update the last session line.

## Do not touch
- eval/questions/*.json (frozen), thresholds files, the retrievers, the refusal code, the prompts of the judge and of ask.

## Acceptance criteria
1. judge() with a runner that always returns text without JSON gives judged False; with valid JSON it gives judged True.
2. judge() sums the cost of every runner call it made, failed repeats included.
3. evaluate_answers with a failing judge reports unjudged equal to the number of non-refused questions and does not put 0.0 into the faithfulness mean of the judged ones (test: two judged rows 1.0 and 0.5 plus one unjudged row give 0.75).
4. judge_cost_usd_per_question in the report equals the mean judge cost per answerable question.
5. eval-answers prints the unjudged count and the judge cost; the --out JSON contains unjudged and judge_cost_usd_per_question.
6. eval-answers --gate exits non-zero when unjudged is above 0, with a message naming the count; with all questions judged the gate works as before.
7. Existing tests stay green; no test starts a server, opens a connection or calls a real model.

## Tests
One test per criterion, new tests in tests/test_judge_failure.py.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 71s, verify 3s

| N | criterion | test |
|---|---|---|
| 1 | judge() gives judged False without JSON, True with valid JSON | `test_judge_marks_unparsable_runs_as_not_judged` |
| 2 | judge() sums the cost of every runner call, failed repeats included | `test_judge_sums_cost_of_every_call` |
| 3 | Unjudged rows are counted and left out of the means (1.0 and 0.5 plus one unjudged give 0.75) | `test_unjudged_rows_are_left_out_of_the_means` |
| 4 | judge_cost_usd_per_question is the mean judge cost per answerable question | `test_judge_cost_per_question_is_the_mean_over_answerable_questions` |
| 5 | eval-answers prints the unjudged count and judge cost; the --out JSON contains both | `test_eval_answers_prints_and_writes_unjudged_and_judge_cost` |
| 6 | --gate fails with the count when unjudged is above 0; otherwise works as before | `test_gate_fails_when_a_question_was_not_judged` (the existing `test_cli_answers_gate` also passes) |
| 7 | Existing tests stay green; no server, connection or real model | `test_judge_failure_run_opens_no_connection_and_starts_no_process`, plus the full suite. The test blocks socket connect and bind and process start for one eval-answers run; for the other new tests this rests on their fake runners and bm25 |

## Changed files

- `docsearch/judge.py`
- `docsearch/answers.py`
- `docsearch/cli.py`
- `tests/test_judge_failure.py` (new)
- `docs/DECISIONS.md` (entry 005)
- `docs/STATE.md` (last session line)
- `docs/Reports/003.md` (this report)

## Test result

`uv run --with pytest --with numpy python -m pytest -q`

- Before the code change, with the new tests: 7 failed, 238 passed. The 7 failures were the new tests.
- After the change: 245 passed, 1 warning (Starlette deprecation).

## Left to do

Nothing in the specification. No real model was run, so the 10 control questions have not been measured again. Nothing was committed.

Noticed outside the scope, not changed:

- `report` and the MLflow tracking do not show the unjudged count or the judge cost, so a result with unjudged questions looks complete there.
- A judge reply with `"cited": null` raises TypeError in `parse_judge_output`, which `judge()` does not catch, so the run stops (read from the code, not run).
- A judge reply of `[]` counts as judged, with faithfulness 0.0. This follows the specification (it was parsed), but may be another form of judge failure.
- `eval/baseline/answers-fastapi-hybrid-holdout-qwen.json` has the old format, without the new fields.
- The planning documents in Claude Docs were not updated.
Stats: build 71s, verify 3s

```
