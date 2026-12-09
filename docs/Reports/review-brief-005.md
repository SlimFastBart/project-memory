# Review brief for task 005
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 790986430c673cdb75627f7be0fc010b5eccfd21 (git diff 790986430c673cdb75627f7be0fc010b5eccfd21...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-005.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md          |  8 +++++-
 docs/Reports/005.md        | 32 +++++++++++++++++++++++
 docs/STATE.md              |  2 +-
 docsearch/ask.py           |  2 +-
 tests/test_cheap_call.py   |  2 +-
 tests/test_prompt_rules.py | 63 ++++++++++++++++++++++++++++++++++++++++++++++
 6 files changed, 105 insertions(+), 4 deletions(-)
```

## Spec
```
# Task 005: the answer prompt must forbid answers made only of fragment numbers

Status: todo   Depends on: 004   Model: sonnet   Turns: 40

## Goal
With a local model (qwen2.5:7b through Ollama) and hybrid retrieval, 4 of 10 control questions got an answer made only of fragment numbers, for example "[2] [4]". The prompt rule says only "Mark each claim with the number of the fragment it comes from, like [2]", and the model reads it as "reply with the numbers". Tested by hand on the 4 failing questions and on one good one: replacing that rule line with the text below gives a real sentence with citations for all five (the context window is not the cause: the prompt is about 1000 tokens and a larger window changed nothing).

## Scope
- docsearch/ask.py, function build_prompt: replace the rule line "- Mark each claim with the number of the fragment it comes from, like [2]." with exactly this line: "- Write the answer as full sentences in your own words. After each sentence put the number of the fragment it comes from in square brackets, like [2]. Never reply with only numbers." Every other rule line, the order of the rules and the fragments part stay as they are. SYSTEM_PROMPT stays as it is.
- tests/ (the existing test file that checks build_prompt, find it with a search for build_prompt; plus a new test in tests/test_prompt_rules.py): update any assertion that names the old line; add the new tests below. Fake runners only.
- docs/DECISIONS.md: append the next entry (context: the observed failure and the manual check; decision: the new rule line; consequence: the Claude path gets the same prompt, so the Claude baseline numbers must be measured again, and the model run is a separate step, not part of this task). docs/STATE.md: update the last session line.

## Do not touch
- eval/questions/*.json (frozen), thresholds files, the retrievers, the judge, the refusal marker and its code, the Ollama runner, answers.py.

## Acceptance criteria
1. build_prompt contains the new rule line exactly and does not contain the old line.
2. The other rule lines (answer only from the fragments, the refusal rule with its marker, answer in the language of the question) are still present, in the same order, after the new line's position as before.
3. The prompt for a question with three fake fragments still lists the fragments as [1], [2], [3] with their path and headings, unchanged.
4. A fake runner that returns "Use the flag [1]." gives an answer that cited_numbers reads as [1] (the citation path still works).
5. Existing tests stay green; no test starts a server, opens a connection or calls a real model.

## Tests
One test per criterion in tests/test_prompt_rules.py; update the old assertions in the existing build_prompt test.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 40s, verify 3s

# Task 005: the answer prompt forbids answers made only of fragment numbers

| N | criterion | test |
|---|---|---|
| 1 | The new rule line is present exactly, the old line is gone | `tests/test_prompt_rules.py::test_new_rule_line_replaces_old_one` |
| 2 | The other rule lines are present, in the same order | `tests/test_prompt_rules.py::test_other_rules_keep_their_order` |
| 3 | Three fragments are listed as [1], [2], [3] with path and headings, unchanged | `tests/test_prompt_rules.py::test_fragments_part_unchanged` |
| 4 | "Use the flag [1]." from a fake runner is read as [1] | `tests/test_prompt_rules.py::test_cited_answer_from_fake_runner_is_read` |
| 5 | Existing tests stay green; no server, connection or real model | `tests/test_prompt_rules.py::test_prompt_path_opens_no_process_or_connection` and the full run. The test blocks processes and connections for the `ask` path only, not for the whole suite. |

## Changed files
- `docsearch/ask.py`: one rule line in `build_prompt`.
- `tests/test_prompt_rules.py`: new, five tests.
- `tests/test_cheap_call.py`: the assertion that named the old line.
- `docs/DECISIONS.md`: entry 007.
- `docs/STATE.md`: last session line.
- `docs/Reports/005.md`: this report.

## Test result
`uv run --with pytest --with numpy python -m pytest -q`
- Before the change to `ask.py`: 3 failed, 255 passed (the updated old assertion and the tests for criteria 1 and 2). The tests for criteria 3, 4 and 5 check behaviour that must not change, so they passed before and after.
- After: 258 passed, 1 warning (Starlette deprecation).

## Left to do
- Measure the Claude baseline again: the Claude path uses the same prompt.
- Run the local model on the control questions. No model was called in this task, so the effect of the new line rests on the manual check described in the specification.
- Nothing was committed.
Stats: build 40s, verify 3s

```
