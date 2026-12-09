Review: PASS

Task 005 does what the spec asks, and I found nothing that blocks it. I reviewed `git diff 7909864...HEAD` by reading it. As the brief requires, I ran no tests, so "258 passed" and "3 failed before the change" are the report's figures. The 3 earlier failures do match what the diff would produce.

## Acceptance criteria

| # | Result | Evidence |
|---|---|---|
| 1 | Met | `docsearch/ask.py:103` has the new line exactly as the spec gives it. The old line is gone from the code. `test_new_rule_line_replaces_old_one` checks both. |
| 2 | Met | The other three rules are unchanged and in the same order. `test_other_rules_keep_their_order` compares the whole rules block. |
| 3 | Met | The fragment-building code was not touched. `test_fragments_part_unchanged` checks `[1]` to `[3]` with their paths and headings. |
| 4 | Met | `test_cited_answer_from_fake_runner_is_read` checks both `cited_numbers` and the returned sources. |
| 5 | Met, with the suite result taken from the report | The new tests use fake runners only. The no-process, no-connection test covers just the `ask` path, and the report says so. |

## Scope and project rules
- The only production change is one line. `SYSTEM_PROMPT`, the refusal code, the retrievers, the judge, the question sets and the thresholds are untouched.
- The old assertion was in `tests/test_cheap_call.py:111` and is updated. `tests/test_ask.py` also tests `build_prompt`, but it never named the old line.
- `docsearch/graph.py` uses the same `build_prompt`, so the graph engine gets the new rule too.
- Decision 007 has context, decision and consequence, and `docs/STATE.md` is updated.

## Notes (not blocking)
- **Refusals could pick up a citation.** "After each sentence put the number..." may lead a model to add `[n]` to the refusal sentence.
  - With the `NO_ANSWER:` marker, the reply still counts as a refusal, but the `[n]` stays in the text shown.
  - Without the marker, `split_refusal` needs an exact match with the refusal sentence. A trailing `[n]` would make the reply count as a normal answer.
  - I have not seen this happen. Check the unanswerable questions for it in the separate model run.
- **The effect on the model is unverified here.** The tests prove the prompt text, not that qwen2.5:7b stops replying with bare numbers. That rests on the manual check described in the spec.
- **Old results are not comparable.** Answer results measured with the previous prompt need measuring again, including the Claude baseline, as decision 007 says.
- **One report line is out of date.** `docs/Reports/005.md` says "Nothing was committed", but the work is in commit `7f06a81` ("Job 005").
