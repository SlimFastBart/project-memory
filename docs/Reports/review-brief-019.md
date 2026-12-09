# Review brief for task 019
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: a03eb20d79c81d03fcdd97d64a44c8f20b97a4ac (git diff a03eb20d79c81d03fcdd97d64a44c8f20b97a4ac...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-019.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 README.md            | 29 ++++++++++++++++++++++++++++-
 docs/DECISIONS.md    |  8 ++++++++
 docs/Reports/019.md  | 22 ++++++++++++++++++++++
 tests/test_readme.py | 26 ++++++++++++++++++++++++++
 4 files changed, 84 insertions(+), 1 deletion(-)
```

## Spec
```
# Task 019: Highway Code measurements into the README

Status: todo   Depends on: 018   Model: sonnet   Turns: 50

## Goal
The Highway Code corpus was measured once on frozen question sets (files eval/baseline/highway-*-highway-highway.json and eval/baseline/answers-highway-*-highway-highway.json). Put the numbers into the README in the same table format as the other corpora, with honest remarks. Numbers only from those JSON files.

## Scope
- README.md, section "Measured results": add "### The Highway Code (Northern Ireland edition, 2020)" after the Polish traffic act section, in the same format as the others: a retrieval table (bm25 and hybrid; main with 12 questions, holdout with 4; Recall@5 and MRR from the highway-<retriever>-<set>-highway-highway.json files, fields recall_at_5 and mrr, rounded to 3 decimals) and two answer tables (one for hybrid retrieval, one for bm25 retrieval, 5 unanswerable questions each; rows Claude and qwen2.5:7b for main and holdout; columns faithfulness, citation accuracy, refusal rate from the answers-highway-<retriever>-<set>-<model>-highway-highway.json files). Read each JSON file for the field names used by the existing sections' source files and take the values exactly; do not compute averages yourself.
- README.md "Limits, honestly": replace the sentence saying the Highway Code measurements are not in the README yet by: the Highway Code questions were written from the document text before any retrieval was run and were not tuned afterwards, the sets are small (12 main, 4 holdout, 5 unanswerable), and English questions are easier for the English embedder, which is why hybrid works here and fails on the Polish act.
- README.md: one sentence under the Highway Code table: qwen2.5:7b answers this English corpus faithfully but cites less accurately than Claude (point at the numbers in the table, do not restate them in prose beyond naming the direction).
- docs/DECISIONS.md: next entry (context: first corpus added after the thresholds were frozen; decision: measured once, thresholds unchanged, numbers published as they came; consequence: if a later change touches retrieval the highway baselines must be rerun).
- tests/test_readme.py: extend the existing decimal-number test only if it needs the new section to be covered (it already compares every decimal in "Measured results" with the files under eval/baseline; keep it passing).

## Do not touch
- eval/ (any file), corpus/, source code, other README sections except the two named, docs/STATE.md.

## Acceptance criteria
1. README contains the heading "The Highway Code" inside "Measured results" and tables with rows for bm25 and hybrid, and rows for Claude and qwen2.5:7b.
2. Every decimal number in the Measured results section appears in some JSON file under eval/baseline (existing test), and the highway tables contain at least 20 such numbers.
3. The sentence about "not in this README yet" is gone; the new limits sentence mentions "before any retrieval was run".
4. Existing tests stay green (358 plus any new); no network, no model.

## Tests
Extend tests/test_readme.py with one test per criterion 1-3. Tests of new behaviour fail before the change; say so in the decision entry.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 74s, verify 28s

| N | criterion | test |
|---|---|---|
| 1 | README has "The Highway Code" inside Measured results, rows bm25, hybrid, Claude, qwen2.5:7b | test_highway_section_has_retriever_and_model_rows |
| 2 | Every decimal in Measured results is in eval/baseline; highway tables have at least 20 such numbers (32) | test_measured_numbers_come_from_baseline_files, test_highway_tables_have_enough_baseline_numbers |
| 3 | "not in this README yet" gone; limits mention "before any retrieval was run" | test_limits_cover_highway_honestly |
| 4 | Existing tests stay green, no network, no model | full run: 361 passed (358 + 3 new) |

Changed files: README.md, docs/DECISIONS.md (entry 023), tests/test_readme.py, docs/Reports/019.md.

Test result: `uv run --with pytest --with numpy python -m pytest -q` gave 361 passed, 1 warning (a starlette deprecation warning that was already there).

Notes:
- Values were copied from the top-level fields of the 12 JSON files and rounded to 3 decimals. Nothing was averaged.
- The new tests were not run against the old README, so "fail before the change" follows from the old README having no highway section and still containing the "not in this README yet" sentence.
- The Limits sentence reads "...and were not tuned afterwards, but the sets are small...", which differs slightly from the spec's wording.

Left to do: nothing. If retrieval changes later, rerun the highway baselines and update the README table (decision 023).
Stats: build 74s, verify 28s

```
