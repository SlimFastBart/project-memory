# Review brief for task 009
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: c952903e2f9284873abeb167ac78110c6ae6a702 (git diff c952903e2f9284873abeb167ac78110c6ae6a702...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-009.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md            | 11 +++++++-
 docs/Reports/009.md          | 48 +++++++++++++++++++++++++++++++
 docs/STATE.md                |  2 +-
 docsearch/cli.py             | 15 +++++-----
 docsearch/corpus.py          |  6 ++--
 docsearch/evalset.py         |  5 ++++
 docsearch/metrics.py         | 17 ++++++++++-
 tests/test_corpus_by_name.py | 20 +++++++------
 tests/test_page_metrics.py   | 32 +++++++++++++++++++++
 tests/test_ustawa_corpus.py  | 67 ++++++++++++++++++++++++++++++++++++++++++++
 10 files changed, 201 insertions(+), 22 deletions(-)
```

## Spec
```
# Task 009: page-aware retrieval metrics and the ustawa corpus

Status: todo   Depends on: 008   Model: sonnet   Turns: 60

## Goal
Phase 2 gate: citation correctness on a PDF is measured. The frozen question files eval/questions/ustawa-*.json name the file as "ustawa/prawo-o-ruchu-drogowym-2024-1251.pdf" and give the pages of the source ("pages": [24]). Today --corpus ustawa stops with "PDF reading is not available yet". This task enables it, makes the document paths match the question files, and counts a retrieval hit only when the retrieved chunk is on a gold page.

## Scope
- docsearch/corpus.py, load_corpus: new optional argument prefix (default ""); every Document path becomes prefix + relative path. Default behaviour unchanged.
- docsearch/evalset.py: new function corpus_prefix(name) that returns "ustawa/" for the corpus name "ustawa" and "" for any other name or None.
- docsearch/cli.py: _select_corpus no longer raises for "ustawa"; it returns the folder root / "corpus" / "ustawa" and the name "ustawa". Every place in cli.py that builds the documents for a named corpus (the calls to load_corpus in build_retriever and the other two places that call it) passes prefix=corpus_prefix(name), so the paths read "ustawa/prawo-o-ruchu-drogowym-2024-1251.pdf". For a folder given by path the prefix stays "".
- docsearch/metrics.py, evaluate_retrieval: for a question with a non-empty pages tuple a result counts as a hit only if its doc_path is in q.files AND the page of its chunk is in q.pages. The page of a chunk is the number N of the last heading of the form "Page N" in chunk.headings; a chunk without such a heading has no page and is not a hit for a question with pages. Questions with empty pages are measured as before (file only). Recall@5, MRR and the misses list use this rule. The helper functions recall_at_k and reciprocal_rank keep their signatures.
- tests/test_corpus_by_name.py: replace the test that expects "PDF reading is not available yet" (test_ustawa_says_pdf_reading_is_not_available) with tests for the criteria below.
- tests/test_page_metrics.py (new), tests/test_ustawa_corpus.py (new).
- docs/DECISIONS.md: append the next entry (context: phase 2 gate; decision: page-aware hit rule, ustawa paths carry the "ustawa/" prefix because the frozen question files do; consequence: Recall@5 on ustawa is counted per page, the file-only rule stays for corpora without pages). docs/STATE.md: update the last session line.

## Do not touch
- eval/questions/*.json (frozen), eval/baseline/, docsearch/chunking.py, the prompt rules, the judge, the Ollama runner.

## Acceptance criteria
1. load_corpus(root, prefix="x/") on a folder with a.md returns the path "x/a.md"; without prefix it returns "a.md".
2. corpus_prefix("ustawa") == "ustawa/"; corpus_prefix("docker") == ""; corpus_prefix(None) == "".
3. evaluate_retrieval with a question that has files ("u/a.pdf",) and pages (24,): a search that returns a chunk of u/a.pdf with headings ("a", "Page 24") first gives Recall@5 1.0 and MRR 1.0; a search that returns only a chunk of u/a.pdf with headings ("a", "Page 25") gives 0.0 and lists the question in misses; a chunk of u/a.pdf with headings ("a",) and no page gives 0.0.
4. With the same question, a result list where the page-24 chunk is third gives MRR 1/3.
5. A question without pages and with files ("a.md",) is measured as before (file match only): a chunk of a.md with any headings gives Recall@5 1.0.
6. The command eval-retrieval --corpus ustawa, run in a temporary repo root that has corpus/ustawa/x.pdf (a tiny two-page PDF written by the test helper from task 008) and eval/questions/ustawa-questions.json, ustawa-holdout.json and ustawa-unanswerable.json with one question each: it exits 0, prints no "not available" text and reports Recall@5 1.0 when the gold page is the page that contains the question words and 0.0 when the gold page is the other page (the question file names "ustawa/x.pdf"). Use the same way of running a command in a temporary root as the existing tests in tests/test_corpus_by_name.py.
7. Real data, no model: load the real corpus/ustawa folder with prefix "ustawa/"; for every question in eval/questions/ustawa-questions.json and ustawa-holdout.json, check_eval_set reports no problem for the paths, and every page number of the question exists as a "## Page N" section of the loaded document text. Skip this test with pytest.skip if corpus/ustawa/prawo-o-ruchu-drogowym-2024-1251.pdf is missing.
8. Existing tests stay green; no test starts a server, opens a connection or calls a real model.

## Tests
One test per criterion. Criteria 3 to 5 in tests/test_page_metrics.py, criteria 1, 2 and 6 in tests/test_corpus_by_name.py or tests/test_ustawa_corpus.py, criterion 7 in tests/test_ustawa_corpus.py.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 82s, verify 7s

| N | criterion | test |
|---|---|---|
| 1 | load_corpus adds the prefix; without it the path is unchanged | test_load_corpus_prefix |
| 2 | corpus_prefix gives "ustawa/" only for ustawa | test_corpus_prefix |
| 3 | A hit needs the gold file and the gold page; a chunk without a page is a miss | test_hit_needs_the_gold_page |
| 4 | Gold-page chunk in third place gives MRR 1/3 | test_reciprocal_rank_counts_from_the_gold_page |
| 5 | A question without pages is matched by file only | test_question_without_pages_matches_the_file_only |
| 6 | eval-retrieval --corpus ustawa: Recall@5 1.0 on the right page, 0.0 on the other | test_eval_retrieval_on_ustawa_counts_pages (eval-answers paths: test_eval_answers_on_ustawa_uses_prefixed_paths) |
| 7 | Real PDF: question paths and pages exist | test_real_ustawa_questions_match_the_real_pdf (ran, not skipped) |
| 8 | Existing tests stay green; no server, connection or real model | No single test: the full suite passes; the new tests use BM25 and fakes only |

## Changed files

- docsearch/corpus.py
- docsearch/evalset.py
- docsearch/cli.py
- docsearch/metrics.py
- tests/test_corpus_by_name.py
- tests/test_page_metrics.py (new)
- tests/test_ustawa_corpus.py (new)
- docs/DECISIONS.md (entry 012)
- docs/STATE.md
- docs/Reports/009.md

## Test result

`uv run --with pytest --with numpy python -m pytest -q` (last run with `-rs` added to list skips)

- Before the change: 273 passed.
- With the new tests and before the code: collection stopped, corpus_prefix did not exist. The tests were not seen failing one by one.
- After the change: 280 passed, none skipped, 1 warning (Starlette deprecation, from a dependency).

## One difference from the specification text

The specification asks for prefix=corpus_prefix(name) at all three load_corpus calls in cli.py. Only build_retriever has a corpus name. The other two (index-pg and ask) take a folder path only, where the prefix must stay "", so they are unchanged. build_retriever has a new optional argument name.

## What is left to do

- Recall@5 and MRR on the real ustawa corpus are not measured: only the test command was allowed.
- Seen by reading bm25.py, not tested: the tokenizer keeps only a-z, 0-9 and "_", so Polish words are split at letters such as "ę" or "ść". This can lower BM25 and hybrid results on ustawa. Check it before judging the numbers.
- eval-retrieval --retriever pgvector --corpus ustawa reads what index-pg stored, and index-pg stores paths without "ustawa/". Every question would count as a miss.
- The page rule applies to retrieval metrics only. Citation accuracy in eval-answers is unchanged and does not compare pages with the gold pages.
- Still open from task 008: a page line that starts with ``` or ~~~ can hide later page headings.
Stats: build 82s, verify 7s

```
