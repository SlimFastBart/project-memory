Review: PASS

Task 006 meets its six criteria. I checked by reading the diff and code; as the brief requires, I did not run the tests. The 259-passed result comes from the builder's report, and the same counts appear in `docs/Reports/run-006.log`.

**Criteria**

1. **New rule line: met.** `docsearch/ask.py:103` matches the spec's line, and the 005 line is gone from the code. `test_new_rule_line_replaces_old_one` checks both.
2. **Other rules and their order: met.** The diff changes only that one line in `ask.py`. `test_other_rules_keep_their_order` compares the whole rules block, including the refusal marker and sentence.
3. **Fragments part: met.** It is unchanged, and `test_fragments_part_unchanged` checks [1] to [3] with path and headings.
4. **Citation read as [1]: met.** Covered by `test_cited_answer_from_fake_runner_is_read`.
5. **Refusal recognised: met.** The new `test_refusal_from_fake_runner_is_recognised` checks `split_refusal` and the reply from `ask` (refused, no sources).
6. **Existing tests green, no real model: met on the reported run.** The new and changed tests use fake runners. The dedicated no-process, no-connection test covers only the prompt path, and the report says so. The older assertion in `tests/test_cheap_call.py:111` still matches the new line.

**Scope and project rules**
- Nothing on the "Do not touch" list changed, and `SYSTEM_PROMPT` is the same.
- Decision 008 has context, decision and consequence, and the last-session line in `docs/STATE.md` is updated.
- The report says the tests for criteria 1 and 2 failed before the change to `ask.py` and passed after it.

**Findings**

None that block the merge.

**Not verified**

No model was called, so the new line's effect on refusal rate and faithfulness has not been measured in the evaluation. The 10/10 figures in decision 008 come from the hand check quoted in the spec. "The refusal rule keeps its force" should be treated as expected until the separate model run confirms it. The report states this under "Left to do".
