Review: PASS

Task 004 meets criteria 1 to 8 as far as reading the code and tests can show. I found no blocking defects. This was a read-only review of `11ea8d0...HEAD` (one commit, `873c656`). I ran no tests, so "8 failed before, 253 passed after" is the builder's claim.

**Audit findings (2 "hard" scope flags): false positives**
The spec's Scope says "report and MLflow tracking: show unjudged, empty_answers and the judge cost per question", and criterion 7 requires it. `docsearch/report.py` and `docsearch/tracking.py` are those two modules; the spec names them by function rather than by path. Both diffs stay within that requirement.

**Criteria**

| N | Result | Basis |
|---|---|---|
| 1 | met | `is_empty_answer` (`docsearch/answers.py:41`) gives the required result for all the listed cases. |
| 2 | met | Empty answers skip the judge and are excluded from `scored`. The test checks the count, two judge calls and the 0.75 mean. |
| 3 | met | The empty row has `refused=False` and `judged=True`, so it is not counted in `unjudged`. |
| 4 | met | `judge()` skips an empty claim list, so a run with only `[]` replies returns `judged=False`. |
| 5 | met | `item.get("cited") or ()` reads null as no citations. |
| 6 | met | The count is printed and reaches `--out` through `asdict`. `--gate` returns 1 and names the count. |
| 7 | met | The optional keys appear in the report and MLflow metrics only when present. The test covers new, old and mixed files. |
| 8 | met by reading | The new tests use fake runners, retrievers and trackers. The connection and process guard covers only its own test, as the report says. |

**Constraints**
- The diff touches no question sets, thresholds, retrievers, prompts or refusal code.
- Decision 006 and the `docs/STATE.md` line are present.
- A refusal is still checked before the empty check, in both the plain and graph engines' replies.

**Non-blocking notes**
- **Rows in the `--out` JSON:** an empty row reads `judged: true, faithfulness: 0.0` (`docsearch/answers.py:68`). The report's means exclude it correctly, but anyone averaging the rows themselves must also filter on `empty`.
- **Unanswerable questions:** a markers-only reply there counts as "not refused" and is not included in `empty_answers`. The gate's "above 0" check therefore covers answerable questions only. The spec does not ask for more.
- **All answers empty:** `citation_accuracy` is null, and `report` then rejects that result file with exit 2. From reading the code, the old code produced the same null when the judge returned `[]` for every answer, so this is not new. It is worth a follow-up task, because such a run cannot show its `empty_answers` count in the report.
- **Limits the builder already listed:**
  - `[2], [4]`, `[2] [4].` and `[1, 2]` are not counted as empty. This follows the spec's wording, but a local model could well produce these forms.
  - A `cited` value such as `5` or `[null]` still raises `TypeError` and stops the run.
