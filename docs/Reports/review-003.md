Review: PASS

Task 003 meets all seven acceptance criteria and I found no blocking defect. I reviewed by reading the code and diff only. As the brief requires, I did not run the tests, so "245 passed" and "7 new tests failed on the old code" rest on the builder's report.

## Criteria

| N | Result | Evidence |
|---|---|---|
| 1 | Met | `docsearch/judge.py:98-107` returns `judged` False only when no repeat was parsed; faithfulness stays 0.0 in that case. |
| 2 | Met | `docsearch/judge.py:90-92` adds the cost before parsing, so replies that fail to parse are counted. |
| 3 | Met | `docsearch/answers.py:74-76` averages only judged, non-refused rows, and line 86 counts the unjudged ones. The test covers the 0.75 case. |
| 4 | Met | `docsearch/answers.py:87` takes the mean over all answerable rows, with refusals counting as 0. `cost_usd_per_question` is unchanged. |
| 5 | Met | `docsearch/cli.py:469-470` prints both values, and `asdict(report)` puts them in the `--out` JSON. |
| 6 | Met | `docsearch/cli.py:479-480` adds a gate failure that names the count. With everything judged, the gate behaves as before. |
| 7 | Met, by reading and the report | The new tests use fake runners and a temporary corpus. The added dataclass fields have defaults. |

## Scope and project rules
- The diff contains only the files the spec calls for, plus the task report.
- Question sets, thresholds, retrievers, refusal code and prompts are unchanged.
- Decision 005 has context, decision and consequence, and the last session line in `docs/STATE.md` is updated.

## Non-blocking notes (follow-up candidates)
1. **`report` and MLflow tracking hide the new values.** `docsearch/report.py` and `docsearch/tracking.py` show neither `unjudged` nor the judge cost. A run with unjudged questions therefore looks complete there, which matters given the goal that a measured result must not hide either. The spec's scope did not include these files, and the builder reported the gap.
2. **A malformed judge reply can still stop the run.** `"cited": null`, or any non-iterable value, raises `TypeError` at `docsearch/judge.py:64`, which `judge()` does not catch. The whole evaluation would be lost, including the calls already paid for. This predates the task and is worth a small task of its own.
3. **An empty list counts as judged.** A reply of `[]` gives `judged` True with faithfulness 0.0. The parser also takes the text between the first `[` and the last `]`, so a refusal by the judge that contains `[]` would score as unfaithful. This follows the spec's "parsed" rule.
4. **Some judge cost cannot be counted.** If the `claude` output is not valid JSON, `parse_claude_output` raises a `ValueError` inside the runner. `judge()` skips that repeat, and its cost is never known.
5. **A run with nothing judged still prints `Faithfulness: 0.000`.** With `--gate`, it can also report faithfulness below the threshold and citation accuracy missing, next to the "not judged" line. Decision 005 records the 0.000 display, so read it together with the `Unjudged` count.
