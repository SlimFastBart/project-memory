Review: PASS

**Scope.** The diff touches only `docs/ARCHITECTURE.md`, `tests/test_architecture_doc.py`, `docs/DECISIONS.md` and the report. Nothing in "Do not touch" was changed. I did not run the tests myself. I relied on the report's 430 passed, 1 skipped, and on reading the code.

**Criterion 1: six sections in order.** All six headings are present in the required order (What it is, Module map, Flow of one question, Extension points, Evaluation, What is not here). The page is 110 lines, well under the 250 limit. Section 1 has 3 sentences. `test_sections_in_order` checks the order.

**Criterion 2: every module named.** `docsearch/` has 31 `.py` files besides `__init__` and `__main__`. All 31 are in the module table, and `__init__` and `__main__` get a closing line. The table follows the requested order (corpus, chunking, bm25, vectors, hybrid, retrieval, ask/answers/promtext, refusal, render, api, mcp_server, cli, then the evaluation modules, then the rest). `test_every_module_is_named` guards this.

**Criterion 3: names exist.** I grepped about 30 of the functions, files and constants the page names. They all exist where the page says, including `ask_endpoint`, `pick`, `backends`, `resolve_prompt_style`, `_default_factory`, `_make_backend_runner`, `build_retriever`, `split_refusal`, `cited_numbers`, `_page_of`, `_call_search`, `handle_message`, `UPLOAD_EXTENSIONS`, `_pdf_text` and `best_excerpt`. The `corpus_files`, `read_document`, `resolve_backend`, `ollama_runner` and `corpus_prefix` names were not in my grep. The new test checks them, along with `check_answer_gate`, so seven distinct names are covered, above the required five. The test files, `corpus/corpora.json`, `deploy/docker-compose.full.yml`, both compose files and `eval/answer_thresholds_local.json` named in the page all exist. Decisions 005, 006, 009, 020 and 035 exist in `docs/DECISIONS.md` and match how the page uses them.

**Criterion 4: tests and suite.** The new test file reads the doc, so it fails without it: `test_doc_exists` fails on `is_file()` and the other tests raise `FileNotFoundError`. The builder says it reasoned this from the code and did not run it with the doc removed, which I accept. The tests read local files only, with no network and no model. The suite is reported green.

**Decision entry.** Entry 037 has context, decision and consequence as the spec asks. It follows 035, and I assume 036 exists between them. The consequence matches the spec: adding a module means adding it to the page.

**Extension points.** Each of (a) to (d) gives the file and function to change, the interface to keep, and a guard test. Section 6 gives one line each on how a team would add the missing pieces, and covers the README limits.

**Minor notes, not failures.**
- The "Guard" lines name test files rather than test functions, which the report states openly.
- The (a) to (d) extension text was not exercised by adding a real backend, retriever or corpus, which the report also states openly.
- The audit reported no findings.
