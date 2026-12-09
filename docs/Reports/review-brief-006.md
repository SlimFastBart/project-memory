# Review brief for task 006
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 1752c904f6a00bc86b5760f86fd43ea7c438463c (git diff 1752c904f6a00bc86b5760f86fd43ea7c438463c...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-006.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md          |  8 +++++++-
 docs/Reports/006.md        | 28 ++++++++++++++++++++++++++++
 docs/STATE.md              |  2 +-
 docsearch/ask.py           |  2 +-
 tests/test_prompt_rules.py | 18 +++++++++++++-----
 5 files changed, 50 insertions(+), 8 deletions(-)
```

## Spec
```
# Task 006: the sentence rule applies only when the fragments contain the answer

Status: todo   Depends on: 005   Model: sonnet   Turns: 40

## Goal
Task 005 stopped a local model (qwen2.5:7b) from replying with fragment numbers only, but its rule line also makes the model answer questions the fragments cannot answer: on the 10 unanswerable FastAPI questions the refusal rate fell from 1.0 to 0.4 in the evaluation (4 of 10 in a hand check). Hand check of three rule lines on the 10 unanswerable and 10 control questions, same model, hybrid retrieval: the 005 line refused 4/10, a line with the refusal rule moved first and strengthened refused 7/10, and the line below refused 10/10 and still gave a real sentence for all 10 control questions (0 empty). This task puts that line in.

## Scope
- docsearch/ask.py, function build_prompt: replace the rule line "- Write the answer as full sentences in your own words. After each sentence put the number of the fragment it comes from in square brackets, like [2]. Never reply with only numbers." with exactly this line: "- When the fragments do contain the answer, write the answer as full sentences in your own words. After each sentence put the number of the fragment it comes from in square brackets, like [2]. Never reply with only numbers." Every other rule line, their order, the fragments part and SYSTEM_PROMPT stay as they are.
- tests/test_prompt_rules.py and any other test that names the 005 line (search for "Write the answer as full sentences"): update the assertions to the new line; keep one test per criterion below.
- docs/DECISIONS.md: append the next entry (context: 005 raised the faithfulness but lowered the refusal rate from 1.0 to 0.4; decision: the sentence rule only applies when the fragments contain the answer; consequence: the refusal rule keeps its force, and the model run is measured again as a separate step). docs/STATE.md: update the last session line.

## Do not touch
- eval/questions/*.json (frozen), thresholds files, the retrievers, the judge, the refusal marker and its code, the Ollama runner, answers.py.

## Acceptance criteria
1. build_prompt contains the new rule line exactly and does not contain the 005 line (the line that starts with "- Write the answer as full sentences").
2. The refusal rule line (with its marker and the sentence in the language of the question), the "answer only from the fragments" line and the "answer in the language of the question" line are still present, in the same order as before.
3. The fragments part of the prompt is unchanged: three fake fragments are listed as [1], [2], [3] with path and headings.
4. A fake runner that returns "Use the flag [1]." still gives an answer that cited_numbers reads as [1].
5. A fake runner that returns the refusal marker followed by the refusal sentence is still recognised as a refusal (split_refusal).
6. Existing tests stay green; no test starts a server, opens a connection or calls a real model.

## Tests
One test per criterion in tests/test_prompt_rules.py.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 33s, verify 2s

| N | criterion | test |
|---|-----------|------|
| 1 | The new rule line is in the prompt, the 005 line is not | test_new_rule_line_replaces_old_one |
| 2 | The other rule lines are present, in the same order | test_other_rules_keep_their_order |
| 3 | The fragments part is unchanged | test_fragments_part_unchanged |
| 4 | "Use the flag [1]." is read as [1] | test_cited_answer_from_fake_runner_is_read |
| 5 | The refusal marker and sentence are recognised as a refusal | test_refusal_from_fake_runner_is_recognised |
| 6 | Existing tests stay green; no server, connection or real model | test_prompt_path_opens_no_process_or_connection (covers the prompt path only); full suite: 259 passed; the tests added or changed here use fake runners |

## Changed files
- docsearch/ask.py: the one rule line in build_prompt
- tests/test_prompt_rules.py: new line in the assertions, new test for criterion 5
- docs/DECISIONS.md: entry 008
- docs/STATE.md: last session line
- docs/Reports/006.md: this report

## Test result
`uv run --with pytest --with numpy python -m pytest -q`
- Before the change to ask.py: 2 failed (criteria 1 and 2), 257 passed.
- After: 259 passed, 1 warning (Starlette deprecation).

## Left to do
- Measure the model run again (separate step). No model was called in this task, so the refusal rate and faithfulness with the new line are not verified here. The 10/10 figures in decision 008 come from the hand check quoted in the specification.
Stats: build 33s, verify 2s

```
