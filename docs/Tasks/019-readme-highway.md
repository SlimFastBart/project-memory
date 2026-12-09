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