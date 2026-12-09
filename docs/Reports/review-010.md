Review: PASS

# Review of task 010 (base 3b0d2f1, head 9d0c73b)

The change does what the spec asks. I found no blocking problems.

I checked this by reading the diff and code. I did not run any tests, so the results quoted from the report (286 passed, and 3 failures with the old tokenizer) are unverified.

## Criteria
| N | Result | Basis |
|---|--------|-------|
| 1 | met | `docsearch/bm25.py` uses `\w+`, lowercases and cuts to `STEM_LENGTH = 6`. The test asserts the exact list from the spec. |
| 2 | met | Both inflected forms are asserted to give `["prędko"]`. |
| 3 | met | The exact list is asserted. `api_v2` is 6 characters, so it stays whole. |
| 4 | met | The empty-text case is asserted. |
| 5 | met | The ranking is asserted, plus a check that every query token occurs in the first chunk's text. |
| 6 | met | The chunk with "pip" is asserted to rank first. |
| 7 | met by reading | The only existing test edited is `test_tokenize`, and decision 013 names the change. The new tests use in-memory chunks only. |

## Audit finding: `tests/test_bm25.py` outside scope
This is not a violation. Criterion 7 allows updating tests that fail only because they assert the old tokenization, provided the decision entry names each change.

Both edited lines change only `world_1` to `world_`, which follows from the 6-character cut. The assertions are still exact list comparisons, so nothing is weakened.

## Criterion 5 and "fails before the change"
The report's note is correct. With the old pattern, `pojazdu` and the fragments `pr` and `dko` already match, so the ranking assertion alone would have passed.

The added subset assertion fails with the old tokenizer, because the fragment `ci` from `prędkością` is not in the text. It passes with the new one. This satisfies the spec's fail-before requirement, and the report states the discrepancy openly.

## Scope and rules
- No file under "Do not touch" appears in the diff.
- `Bm25Index` and the signatures are unchanged.
- Decision 013 has context, decision and consequence, including everything the spec listed.
- The last-session line in `docs/STATE.md` is updated.

## Notes (not blocking)
- **The gate is still open.** ustawa Recall@5 has not been measured against 0.90, and the FastAPI and Docker baselines have not been re-measured. The report and `STATE.md` say the gate is unchecked and the baselines need measuring. A green task 010 does not show that phase 2 passes.
- **Prefix collisions.** Words such as `contain`, `container` and `contains`, or long identifiers with a shared start, now count as one token. Decision 013 records this, and the re-measurement should show whether it hurts the English corpora.
- **Decomposed accents.** `\w+` does not match combining marks, so text stored in decomposed (NFD) form would still split at accented letters such as `ę` or `ś`. I did not check whether the ustawa PDF extraction produces such text. It is worth checking if Recall@5 stays low.
