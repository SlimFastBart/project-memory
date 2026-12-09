# Question rewrite vs baseline (classic prompt, Claude Haiku)

Measured 2026-12-07 on the frozen sets. F = faithfulness, C = citation accuracy, R = refusal rate on unanswerable questions. Cell: baseline -> with --rewrite.

| Corpus | Retriever | Set | F | C | R |
|---|---|---|---|---|---|
| highway | hybrid | main | 0.970 -> 0.973 | 0.956 -> 0.694 | 1.000 -> 1.000 |
| highway | hybrid | holdout | 1.000 -> 1.000 | 1.000 -> 0.607 | 1.000 -> 1.000 |
| ustawa | bm25 | main | 0.997 -> 1.000 | 0.997 -> 0.730 | 1.000 -> 1.000 |
| ustawa | bm25 | holdout | 1.000 -> 1.000 | 0.972 -> 0.875 | 1.000 -> 1.000 |
