Review: PASS

Task 009 meets criteria 1 to 7 as far as reading the code and tests can show. I did not run the tests, so criterion 8 and the "280 passed, none skipped" figure rest on the report. The figure matches the diff (273, minus 2 removed cases, plus 9 new ones).

**Criteria**

| N | Result | Basis |
|---|---|---|
| 1 | Met | `docsearch/corpus.py:40` adds the prefix to both Markdown and PDF paths; the default is `""`. Covered by `test_load_corpus_prefix`. |
| 2 | Met | `docsearch/evalset.py:41`. Covered by `test_corpus_prefix`. |
| 3 | Met | `docsearch/metrics.py:13-17` and `:53-56` require the gold file and the gold page, taken from the last `Page N` heading. The test covers a hit, a wrong page and no page. |
| 4 | Met | A result off the gold page keeps its rank as `""`, so a gold-page chunk in third place gives 1/3. |
| 5 | Met | Questions with empty `pages` keep the file-only rule. |
| 6 | Met | `test_eval_retrieval_on_ustawa_counts_pages` checks exit code 0, no "not available" text, and Recall@5 of 1.000 or 0.000 by gold page. |
| 7 | Met | The test loads the real PDF with the prefix, then checks paths and `## Page N` lines. The report says it ran and was not skipped. |
| 8 | Met per report | The new tests use BM25 and fakes only. I saw no server, connection or model call in them. |

**Scope and rules**
- The frozen question files, `eval/baseline/`, `chunking.py`, the judge and the Ollama runner are not in the diff.
- Decision 012 has context, decision and consequence, and `docs/STATE.md` is updated.
- **Difference from the spec, accepted:** only `build_retriever` gets the prefix. The other two `load_corpus` calls (`docsearch/cli.py:210` for `index-pg`, `:803` for `ask`) take a folder path and have no corpus name, so the prefix there must stay `""`. The report states this.
- **Test-first rule:** the report says the new tests were only seen failing as a collection error. From the old code, the tests for criteria 3, 4 and 6 would also have failed on their assertions. I did not run them to confirm it.

**Findings (none blocking)**
1. **Spacing slip added by this diff:** `docsearch/cli.py:452` reads `eval_set =_load_questions_for(...)` and `:619` reads `questions =getattr(...)`. Each needs a space after `=`.
2. **pgvector on ustawa scores zero:** `eval-retrieval --retriever pgvector --corpus ustawa` is no longer refused. `index-pg` stores paths without `ustawa/`, so every question would count as a miss, with no warning. The report lists this; it needs a follow-up task before any pgvector number for ustawa is used.
3. **Real-data page chunks are not checked:** criterion 7 looks for `## Page N` in the document text, not in the chunk headings that the metric reads. A PDF line starting with ```` ``` ```` or `~~~` would hide later page headings from the chunker (open since task 008). I did not check whether the real PDF has such a line. Check this before trusting the ustawa numbers.
4. **Polish tokenizing:** I confirmed the report's note. `docsearch/bm25.py:9` keeps only `a-z`, `0-9` and `_`, so Polish words are split at accented letters. This is outside this task but will affect BM25 and hybrid results on ustawa.

**Still open:** the phase 2 goal is only partly measured. Recall@5 and MRR on the real ustawa corpus have not been run. Citation accuracy in `eval-answers` was not changed to compare pages, and the task's scope did not ask for that.
