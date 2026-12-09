# Prompt style: classic vs question-first

Measured 2026-12-07 on the frozen question sets, judge Claude Haiku (work account). F = faithfulness, C = citation accuracy, R = refusal rate on the unanswerable questions. Each cell: classic -> question-first.

| Corpus | Set | Model | F | C | R |
|---|---|---|---|---|---|
| highway | main | claude | 0.970 -> 1.000 | 0.956 -> 0.990 | 1.000 -> 1.000 |
| highway | main | qwen | 1.000 -> 1.000 | 0.636 -> 0.977 | 1.000 -> 1.000 |
| highway | holdout | claude | 1.000 -> 1.000 | 1.000 -> 1.000 | 1.000 -> 1.000 |
| highway | holdout | qwen | 1.000 -> 1.000 | 0.528 -> 1.000 | 1.000 -> 1.000 |
| ustawa | main | claude | 0.997 -> 0.986 | 0.997 -> 0.981 | 1.000 -> 1.000 |
| ustawa | main | qwen | 0.378 -> 0.625 | 0.033 -> 0.250 | 1.000 -> 1.000 |
| ustawa | holdout | claude | 1.000 -> 1.000 | 0.972 -> 1.000 | 1.000 -> 1.000 |
| ustawa | holdout | qwen | 0.097 -> 0.278 | 0.097 -> 0.000 | 1.000 -> 1.000 |
| fastapi | main | claude | 0.987 -> 0.992 | 0.979 -> 0.985 | 1.000 -> 1.000 |
| fastapi | main | qwen | 0.980 -> 0.954 | 0.866 -> 0.854 | 1.000 -> 1.000 |
| fastapi | holdout | claude | 1.000 -> 0.993 | 1.000 -> 0.981 | 1.000 -> 1.000 |
| fastapi | holdout | qwen | 0.993 -> 0.995 | 0.916 -> 0.915 | 1.000 -> 1.000 |
| docker | main | claude | 0.991 -> 0.974 | 0.955 -> 0.983 | 1.000 -> 1.000 |
| docker | main | qwen | 0.939 -> 0.942 | 0.737 -> 0.890 | 0.917 -> 0.833 |
| docker | holdout | claude | 1.000 -> 0.983 | 1.000 -> 0.936 | 1.000 -> 1.000 |
| docker | holdout | qwen | 0.931 -> 0.917 | 0.833 -> 0.708 | 0.917 -> 0.833 |
