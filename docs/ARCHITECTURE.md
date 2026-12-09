# Architecture

A map for a team that takes the project over. Reasons for each choice are in [DECISIONS.md](DECISIONS.md).

## 1. What it is

project-memory indexes Markdown and PDF files and answers questions about them with citations.
It is used through a web page and HTTP API, a command line, and an MCP server for agents.
The answer model is reached only through the `claude` command line tool or a local Ollama model, and the evaluation of retrieval and answers is part of the code.

## 2. Module map

Every module in `docsearch/` is listed. The order follows one question.

| Module | Job |
|---|---|
| `corpus.py` | Reads `.md` and `.pdf` files into `Document` objects (`load_corpus`, `read_document`). A PDF gets one `## Page N` section per page. |
| `chunking.py` | Splits a `Document` into `Chunk` objects along headings (`chunk_corpus`, `split_document`). |
| `bm25.py` | `tokenize`, the `Result` type and `Bm25Index`, keyword search with 6-character stems. |
| `vectors.py` | `VectorIndex` (embeddings, `.npz` cache) and `fastembed_embedder`. |
| `hybrid.py` | `rrf` and `HybridIndex`: merges the BM25 and vector rankings. |
| `retrieval.py` | The `Retriever` protocol: `search(query, limit) -> list[Result]`. |
| `ask.py` | `build_prompt`, `ask`, `Runner`, `ModelAnswer`, `Reply`, `make_runner` (the `claude` runner), refusal text. |
| `answers.py` | `evaluate_answers`: runs questions, judge and counters for the answer evaluation. |
| `promtext.py` | `Metrics`: counters for the `/metrics` endpoint in Prometheus text format. |
| `refusal.py` | `refusal_rate`: share of unanswerable questions that are refused. |
| `render.py` | `parse_answer`: turns the answer text into paragraph and list blocks with citation spans. |
| `api.py` | `create_app`: FastAPI app with the page, `/ask`, `/search`, `/corpora`, `/backends`, uploads. |
| `mcp_server.py` | MCP server over stdio with `search_docs` and `refresh_docs` (`handle_message`, `serve`). |
| `cli.py` | The command line: `serve`, `mcp`, `sync`, `report`, `eval-retrieval`, `eval-answers`, `eval-injection`, `index-pg`, `ask`. |
| `evalset.py` | `Question`, `EvalSet`, `CORPORA`, `load_corpus_set`, `corpus_prefix`. |
| `metrics.py` | `recall_at_k`, `reciprocal_rank`, `evaluate_retrieval`. |
| `judge.py` | `judge`: a model scores each claim of an answer for faithfulness and citation. |
| `report.py` | `render_report`: builds the Markdown comparison from the result files. |
| `gate.py` | Frozen thresholds and `check_gate`, `check_answer_gate`. |
| `trace.py` | `TraceEntry`, `append_trace`, `read_trace`: one line per request. |
| `tracking.py` | `log_runs`, `mlflow_tracker`: optional MLflow logging of evaluation runs. |
| `backend.py` | `resolve_backend`: picks `claude` or `ollama` and the model. |
| `ollama.py` | `ollama_runner` and `ollama_models`: the local-model runner. |
| `excerpt.py` | `best_excerpt` and `query_terms`: the matching sentence and highlight terms. |
| `graph.py` | `ask_graph`: the same flow as `ask` run as a graph (`--engine graph`). |
| `injection.py` | Prompt injection cases and their gate (`eval-injection`). |
| `live.py` | `LiveIndex`: incremental index with a manifest; used by `sync`, the MCP server and uploads. |
| `pgretriever.py` | `PgIndex`: a `Retriever` over pgvector. |
| `pgstore.py` | pgvector storage: `connect`, `create_schema`, `upsert_chunks`, `search`. |
| `rerank.py` | `RerankedIndex` and `fastembed_reranker`: optional reranking of results. |
| `rewrite.py` | `RewriteIndex`: optional question rewrite before retrieval (off by default). |

`__init__.py` and `__main__.py` hold no logic; `__main__.py` starts `cli.main`.

## 3. Flow of one question

For `POST /ask` with a question:

1. `ask_endpoint` in `api.py` checks that a model exists, then `pick` chooses the corpus index.
2. `backends` and `resolve_backend` choose the model id; the runner comes from `runner_factory` (`make_runner` or `ollama_runner`).
3. `resolve_prompt_style` turns `auto` into `question-first` for `ollama:` models and `classic` otherwise.
4. If rewrite is on, the index is wrapped in `RewriteIndex`.
5. `ask` (or `ask_graph` with the graph engine) calls `index.search(question, limit)`. The index was built by `build_retriever` in `cli.py`: `load_corpus`, `chunk_corpus`, then `Bm25Index`, `VectorIndex` or `HybridIndex` (`rrf` merges the lists), optionally `RerankedIndex`.
6. With no results, `ask` returns the refusal text without calling the model.
7. `build_prompt` puts the numbered fragments and the question into the prompt, and the runner returns a `ModelAnswer`.
8. `split_refusal` detects a refusal. `cited_numbers` keeps the fragments the answer cites as `[n]`; those become the sources.
9. Back in `api.py`: `parse_answer` makes the blocks, `_page_of` finds the PDF page, `best_excerpt` and `query_terms` add the excerpt and highlight terms, `log` writes `Metrics` and `append_trace`.
10. The JSON has `answer`, `answer_blocks`, `refused`, `terms`, `sources`, `cost_usd`, `seconds`, `model`.

`GET /search` runs step 5 only: no model, no trace. From the command line, `ask` in `cli.py` takes the same path from step 5. The MCP tool `search_docs` calls `index.search` through `_call_search`.

## 4. Extension points

**(a) Another model backend.**
- Change: `resolve_backend` in `backend.py` (choose it), `_default_factory` and `backends` in `api.py` (list it, build its runner), `_make_backend_runner` in `cli.py`.
- Keep: a `Runner`, that is `Callable[[str], ModelAnswer]` (`ask.py`). Model ids look like `kind:name`.
- Model on: `ollama_runner` in `ollama.py`.
- Guard: `tests/test_backend.py`, `tests/test_ollama.py`. Tests use fake runners and never call a real model.

**(b) Another retriever.**
- Change: add a class with `search(query, limit) -> list[Result]` and select it in `build_retriever` in `cli.py` (and the `--retriever` check in `serve`, `eval_retrieval`).
- Keep: the `Retriever` protocol in `retrieval.py`. A result is a `Result` holding a `Chunk`, so `doc_path` and `headings` (for the page) must be set.
- Model on: `HybridIndex` in `hybrid.py`, `PgIndex` in `pgretriever.py`.
- Guard: `tests/test_hybrid.py`, `tests/test_corpus_by_name.py`; `eval-retrieval --retriever` measures it.

**(c) Another file type besides .md and .pdf.**
- Change: `corpus_files` (which files are found) and `read_document` (how one is read) in `corpus.py`. `_pdf_text` is the model for a binary format. The upload rule `UPLOAD_EXTENSIONS` in `api.py` is a separate list.
- Keep: `read_document` returns a `Document(path, title, text)` or `None`; Markdown headings (`##`) are what `chunk_corpus` splits on.
- Guard: `tests/test_corpus.py`, `tests/test_upload.py`.

**(d) Another corpus.**
- Change: put the files in `corpus/NAME` and add the name to `CORPORA` in `evalset.py`. Add `corpus/corpora.json` info (read by `serve`) and, if question files name the documents as `NAME/FILE`, extend `corpus_prefix`. Question files go to `eval/questions/NAME-questions.json`, `NAME-holdout.json`, `NAME-unanswerable.json`. Each corpus needs its licence file.
- Keep: file names in question files equal the document paths from `load_corpus`.
- Guard: `tests/test_highway_corpus.py` (the last corpus added), `tests/test_corpus_by_name.py`, `tests/test_evalset.py`.

## 5. Evaluation

A frozen question set is a file in `eval/questions` written before the code it measures. It is not edited. A change needs a decision entry and the owner's word.

Commands (`python -m docsearch ...`):

- `eval-retrieval --corpus NAME --set main|holdout`: Recall@5 and MRR (`evaluate_retrieval`).
- `eval-answers --corpus NAME`: faithfulness and citation accuracy (`judge` through `evaluate_answers`) and refusal rate (`refusal_rate`).
- `eval-injection`: prompt injection cases.
- `report`: Markdown tables from the result files (`render_report`).

`--gate` on `eval-retrieval` and `eval-answers` fails the run when a number is below its threshold (`check_gate`, `check_answer_gate`). The thresholds are frozen by decision 009 in `eval/thresholds.json`, `eval/answer_thresholds.json` and `eval/answer_thresholds_local.json`. Changing one needs a new decision entry and a changed `tests/test_frozen_thresholds.py`. Answers not judged and empty answers are counted and fail the gate (decisions 005, 006).

## 6. What is not here

- **No login or users.** Every uploaded file is visible to everyone, and upload has no authentication (decision 020). A team would put an authenticating proxy in front, or add per-user corpora in `create_app` (the `uploads` and `corpora` mappings).
- **No persistent deployment recipe.** `docker-compose.yml` is a no-model demo; `docker-compose.upload.yml` has a volume for uploads only. A team would write its own compose or deploy files; `deploy/docker-compose.full.yml` is an old starting point.
- **No queue for long uploads.** `POST /upload` syncs the index inside the request. A team would move the `sync` call in `uploads` to a background worker.
- **Fixed limits** (see the README "Limits" section): the question sets are small, there is no OCR for scanned PDFs, uploads are `.md` and `.pdf` up to 20 MB (`--max-upload-mb`), the live index misses a change that keeps size and mtime (decision 035), and one MCP server serves one corpus. A team would lift each one in the module named in section 4.
