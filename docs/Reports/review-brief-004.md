# Review brief for task 004
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 11ea8d0cc46cb262fc1d8b3338f289bd0601c3a0 (git diff 11ea8d0cc46cb262fc1d8b3338f289bd0601c3a0...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-004.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| hard | scope | docsearch/report.py changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
| hard | scope | docsearch/tracking.py changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
## Diff stat
```
 docs/DECISIONS.md           |  13 +++-
 docs/Reports/004.md         |  40 ++++++++++
 docs/STATE.md               |   2 +-
 docsearch/answers.py        |  13 +++-
 docsearch/cli.py            |   3 +
 docsearch/judge.py          |   4 +-
 docsearch/report.py         |  36 +++++----
 docsearch/tracking.py       |   3 +
 tests/test_empty_answers.py | 184 ++++++++++++++++++++++++++++++++++++++++++++
 9 files changed, 281 insertions(+), 17 deletions(-)
```

## Spec
```
# Task 004: an answer with no content is "no answer", not a faithfulness score of 0

Status: todo   Depends on: 003   Model: sonnet   Turns: 60

## Goal
A run with a local model (qwen2.5:7b through Ollama, hybrid retrieval) showed that the model sometimes returns only citation markers, for example "[2] [4]", with no text. ask() does not mark it as a refusal, the judge finds no claims and returns an empty list, which counts as judged with faithfulness 0.0. The mean then mixes real quality with model failures. Task 003 made unparsable judge output "not judged"; this task closes the same hole for answers with no content, and fixes the smaller issues the builder of 003 found.

## Scope
- docsearch/ask.py or docsearch/answers.py (whichever fits the code better): an answer is "empty" when, after removing citation markers like [1], [2] and whitespace, no text is left. An empty answer is not a refusal. A small pure function does the check.
- docsearch/answers.py: AnswerRow gets empty (bool); AnswerReport gets empty_answers (count). Empty rows are not sent to the judge, are left out of the faithfulness and citation means, and are not counted as unjudged. Refusals stay as they are.
- docsearch/judge.py: a judge reply that parses as an empty list counts as not judged (judged False), like unparsable output. A claim with "cited": null is read as no citations and does not raise.
- docsearch/cli.py: eval-answers prints the empty-answer count and writes it to the --out JSON; with --gate the run also fails when empty_answers is above 0, with a message naming the count.
- report and MLflow tracking: show unjudged, empty_answers and the judge cost per question whenever the result JSON has them (older files without the fields still load).
- tests: fake runners and fake retrievers only; one test per criterion; each new test must fail on the old code.
- docs/DECISIONS.md: append the next entry (context, decision, consequence); docs/STATE.md: update the last session line.

## Do not touch
- eval/questions/*.json (frozen), thresholds files, the retrievers, the prompts of ask and of the judge, the refusal code.

## Acceptance criteria
1. The empty-answer check is true for "[2] [4]", "[1]", "  [3]  " and for an empty string; false for "[1] Use the flag." and for a normal sentence with citations.
2. evaluate_answers with a runner that answers "[2] [4]" reports empty_answers equal to the number of such questions, does not call the judge for them, and leaves them out of the faithfulness mean (two judged rows 1.0 and 0.5 plus one empty row give 0.75).
3. An empty row is not counted in unjudged and is not a refusal.
4. A judge reply "[]" gives judged False, so the row counts as unjudged.
5. A judge reply with "cited": null is parsed without error; that claim has no citations.
6. eval-answers prints the empty-answer count and writes it to --out; with --gate it exits non-zero when empty_answers is above 0, naming the count.
7. report and MLflow tracking show unjudged, empty_answers and judge cost when the fields exist, and still work on old result files without them.
8. Existing tests stay green; no test starts a server, opens a connection or calls a real model.

## Tests
One test per criterion, new tests in tests/test_empty_answers.py.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 91s, verify 3s

| N | criterion | test |
|---|---|---|
| 1 | Empty-answer check: true for markers only and the empty string, false for text with citations | `test_empty_answer_check` |
| 2 | Empty answers are counted, not sent to the judge, left out of the faithfulness mean (0.75 case) | `test_empty_answers_are_counted_not_judged_and_left_out_of_the_mean` |
| 3 | An empty row is not unjudged and not a refusal | `test_empty_row_is_neither_unjudged_nor_a_refusal` |
| 4 | Judge reply `[]` gives judged False | `test_empty_list_from_the_judge_is_not_judged` |
| 5 | `"cited": null` parses as no citations | `test_null_cited_means_no_citations` |
| 6 | eval-answers prints and writes the count; --gate fails and names it | `test_eval_answers_reports_empty_answers_and_gate_fails` |
| 7 | report and MLflow tracking show the new fields when present and load old files | `test_report_and_tracking_show_new_fields_only_when_present` |
| 8 | Existing tests stay green; no server, connection or real model | `test_empty_answer_run_opens_no_connection_and_starts_no_process`, plus the full suite |

All tests are in `tests/test_empty_answers.py`. The guard in the criterion 8 test covers its own run only; for the other tests, the evidence is that they use fake runners, retrievers and trackers.

## Changed files
- `docsearch/answers.py`: `is_empty_answer`, `AnswerRow.empty`, `AnswerReport.empty_answers`
- `docsearch/judge.py`: an empty list is not judged; `"cited": null` is accepted
- `docsearch/cli.py`: prints the empty-answer count; gate failure
- `docsearch/report.py`, `docsearch/tracking.py`: optional unjudged, empty answers and judge cost
- `tests/test_empty_answers.py` (new)
- `docs/DECISIONS.md` (006), `docs/STATE.md`, `docs/Reports/004.md`

In the report's "Model call" table, the new columns appear only if at least one of the two files has the field; the other file shows `n/a`.

## Test result
`uv run --with pytest --with numpy python -m pytest -q`
- Before the code change: 8 failed (all the new tests), 245 passed.
- After: 253 passed, 1 warning (Starlette deprecation).

No run with a real model was made.

## Left to do (outside this task)
- The empty check follows the specification literally: `[2], [4]`, `[2] [4].` and `[1, 2]` leave characters behind, so they are not counted as empty and go to the judge.
- A `cited` value that is neither a list nor null can still stop the run (for example `5` or `[null]` raises `TypeError`).
- `report` rejects a result file whose `citation_accuracy` or `refusal_rate` is null. A run where every answer is empty writes a null citation accuracy. This is from reading the code, not tested.
- When nothing was judged, faithfulness is still shown as 0.000 (as in decision 005).
Stats: build 91s, verify 3s

```
