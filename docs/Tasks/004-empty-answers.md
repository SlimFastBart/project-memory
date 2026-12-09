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