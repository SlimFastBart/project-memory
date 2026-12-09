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