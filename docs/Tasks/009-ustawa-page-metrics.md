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