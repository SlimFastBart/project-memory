# project-memory

Search and cited answers over your own Markdown and PDF files, usable by people (a web page) and by agents (MCP).

![Demo: a question answered with sources, a refusal when the answer is not in the documents, then an uploaded PDF](docs/demo.gif)

![Demo with a local model: the same page answering with qwen2.5:7b through Ollama, no cloud account needed](docs/demo-local.gif)

## Quick start

```
docker compose up
```

Then open http://localhost:8000. No model is needed: the page shows the matching fragments from four demo corpora (FastAPI docs, Docker docs, a Polish traffic act, the Highway Code for Northern Ireland). If port 8000 is taken, change the left side of `"8000:8000"` in `docker-compose.yml`.

## Use it on your own files

Build or update an index of a folder, then serve it to an MCP client:

```
python -m docsearch sync --corpus <dir> --state <state-dir>
python -m docsearch mcp --live --state <state-dir> --corpus <dir>
```

The server offers two tools: `search_docs` (search the documents, get cited fragments) and `refresh_docs` (re-read the folder and report the changed paths). Add or edit files, call `refresh_docs`, and the new content is searchable; there is no rebuild. The server does not look for changes by itself, so call `refresh_docs` after changing files.

To register the server in an MCP client, add an entry like this to its configuration. MCP clients start the server from their own working directory, so point `uv` at this repository with `--directory` (a plain `python -m docsearch` fails with "No module named docsearch" and the client only shows "Connection closed"):

```json
{
  "mcpServers": {
    "project-memory": {
      "command": "uv",
      "args": ["--directory", "<path to this repository>", "run", "--with", "numpy", "--with", "pypdf",
               "python", "-m", "docsearch", "mcp", "--live", "--state", "<state-dir>",
               "--retriever", "bm25", "--corpus", "<dir>"]
    }
  }
}
```

With Claude Code the same thing as a command: `claude mcp add project-memory -- uv --directory <path to this repository> run --with numpy --with pypdf python -m docsearch mcp --live --state <state-dir> --retriever bm25 --corpus <dir>`. Tried with Claude Code on the Highway Code corpus: it called `search_docs` and answered the tyre tread question with the right page. The first start builds the index (about 15 seconds for the Highway Code PDF); later starts reuse it. The server is also tested with the official Python MCP client (`tests/test_mcp_sdk_client.py`, runs when the `mcp` package is installed).

### One-click start on Windows

`.\start-local.ps1` starts the page with all four corpora and uploads switched on, checks that `uv` is installed and the port is free, and opens the browser (`-Retriever hybrid` for vector search, `-NoModel` for search only, `-DryRun` to see the command). Answers need the `claude` command line tool or a local Ollama model.

### Add your own files in the browser

Start the page with uploads switched on, either in Docker (then open http://localhost:8080):

```
docker compose -f docker-compose.upload.yml up
```

or locally:

```
python -m docsearch serve --corpora fastapi,docker,ustawa,highway --no-model --uploads-dir <dir>
```

The page then shows a file box under the search form. Pick a `.md` or `.pdf` file, press "Add file", and it is searchable at once, in the corpus "Your uploads"; there is no rebuild. Files can be removed again from the list. Limits: 20 MB per file (change it with `--max-upload-mb N`), only `.md` and `.pdf`.

Tested on a real document: the official Irish Rules of the Road (268 pages, 13.5 MB) uploads in about 10 seconds and is searchable at once. A page that the PDF library cannot read is skipped and logged, the rest stays searchable, and the upload answer says whether the file was indexed. Uploaded files answer from 8 fragments by default (`--uploads-limit N`) because a long document needs a wider window than the small demo corpora (decision 024).

Upload is off in the public demo (`docker-compose.yml`). It has no authentication, so do not expose it to the internet: use it only on your own machine or a trusted network.

## How it works

- Heading-aware chunking: Markdown is split along its headings, and every fragment keeps its heading.
- BM25 with prefix stemming: words are lowercased Unicode words cut to their first 6 characters (decision 013).
- Optional vector search, and hybrid search that merges both rankings with reciprocal rank fusion (RRF).
- Page-aware PDF hits: a PDF is one document with a section per page, and a hit names its page.
- Citations and refusals: an answer cites the fragments it used, and the system refuses when the fragments do not contain the answer.
- LLM judge: the evaluation scores faithfulness and citation accuracy with a language model as judge.

The reasons behind each choice are in [docs/DECISIONS.md](docs/DECISIONS.md).

## Measured results

All numbers come from the files in `eval/baseline`. Recall@5 is the share of questions whose gold document (for the Polish act, gold page) is among the top 5 hits; MRR is the mean reciprocal rank of the gold hit.

### FastAPI documentation

| Retriever | Main (40 questions) Recall@5 / MRR | Holdout (10 questions) Recall@5 / MRR |
|---|---|---|
| bm25 | 0.900 / 0.754 | 1.000 / 0.900 |
| hybrid | 0.950 / 0.928 | 1.000 / 1.000 |

Answers (hybrid retrieval, 10 unanswerable questions):

| Answer model | Set | Faithfulness | Citation accuracy | Refusal rate |
|---|---|---|---|---|
| Claude | main | 0.987 | 0.979 | 1.000 |
| Claude | holdout | 1.000 | 1.000 | 1.000 |
| qwen2.5:7b | main | 0.980 | 0.866 | 1.000 |
| qwen2.5:7b | holdout | 0.993 | 0.916 | 1.000 |

### Docker documentation

| Retriever | Main (12 questions) Recall@5 / MRR | Holdout (4 questions) Recall@5 / MRR |
|---|---|---|
| bm25 | 1.000 / 0.917 | 1.000 / 0.688 |
| hybrid | 0.917 / 0.931 | 1.000 / 0.800 |

Answers (hybrid retrieval, 12 unanswerable questions):

| Answer model | Set | Faithfulness | Citation accuracy | Refusal rate |
|---|---|---|---|---|
| Claude | main | 0.991 | 0.955 | 1.000 |
| Claude | holdout | 1.000 | 1.000 | 1.000 |
| qwen2.5:7b | main | 0.939 | 0.737 | 0.917 |
| qwen2.5:7b | holdout | 0.931 | 0.833 | 0.917 |

### Polish traffic act (Prawo o ruchu drogowym)

| Retriever | Main (12 questions) Recall@5 / MRR | Holdout (4 questions) Recall@5 / MRR |
|---|---|---|
| bm25 | 0.917 / 0.781 | 1.000 / 0.875 |
| hybrid | 0.500 / 0.276 | 0.750 / 0.238 |

Answers (bm25 retrieval, 4 unanswerable questions):

| Answer model | Set | Faithfulness | Citation accuracy | Refusal rate |
|---|---|---|---|---|
| Claude | main | 0.997 | 0.997 | 1.000 |
| Claude | holdout | 1.000 | 0.972 | 1.000 |
| qwen2.5:7b | main | 0.378 | 0.033 | 1.000 |
| qwen2.5:7b | holdout | 0.097 | 0.097 | 1.000 |

### The Highway Code (Northern Ireland edition, 2020)

| Retriever | Main (12 questions) Recall@5 / MRR | Holdout (4 questions) Recall@5 / MRR |
|---|---|---|
| bm25 | 1.000 / 0.833 | 1.000 / 0.833 |
| hybrid | 1.000 / 1.000 | 1.000 / 0.875 |

Answers (hybrid retrieval, 5 unanswerable questions):

| Answer model | Set | Faithfulness | Citation accuracy | Refusal rate |
|---|---|---|---|---|
| Claude | main | 0.970 | 0.956 | 1.000 |
| Claude | holdout | 1.000 | 1.000 | 1.000 |
| qwen2.5:7b | main | 1.000 | 0.636 | 1.000 |
| qwen2.5:7b | holdout | 1.000 | 0.528 | 1.000 |

Answers (bm25 retrieval, 5 unanswerable questions):

| Answer model | Set | Faithfulness | Citation accuracy | Refusal rate |
|---|---|---|---|---|
| Claude | main | 0.989 | 0.989 | 1.000 |
| Claude | holdout | 1.000 | 1.000 | 1.000 |
| qwen2.5:7b | main | 1.000 | 0.909 | 1.000 |
| qwen2.5:7b | holdout | 1.000 | 0.750 | 1.000 |

qwen2.5:7b answers this English corpus faithfully but cites less accurately than Claude (compare the citation accuracy columns above).

## How the results were measured

**Question sets.** They live in `eval/questions`, three files per corpus: a main set, a holdout (control) set and a set of unanswerable questions. The main set is what the system is measured on; the holdout set is a smaller second set kept apart as a check; the unanswerable questions have no answer in the corpus and test whether the system refuses. Sizes (main / holdout / unanswerable): FastAPI 40 / 10 / 10, Docker 12 / 4 / 12, Polish act 12 / 4 / 4, Highway Code 12 / 4 / 5. The sets and the gate thresholds were frozen before the runs (decision 009), and the sets are not edited afterwards.

**Metrics.**
- Recall@5: the share of questions whose gold document (for the Polish act, gold page) is among the top 5 hits.
- MRR: the mean of 1 / rank of the first gold hit.
- Faithfulness: the share of the claims in an answer that the retrieved fragments support.
- Citation accuracy: the share of cited claims whose cited fragment really supports them.
- Refusal rate: the share of unanswerable questions that the system refuses to answer.

**Who judges.** Faithfulness and citation accuracy are scored by a language model (Claude Haiku in the baseline runs), not by a human. Agreement between the judge and a human was not measured. Read those two columns as an automatic estimate, not as verified truth.
**Negative results, kept on purpose.**
- Query rewriting lowered citation accuracy and stays off (decision 031). Highway Code hybrid, main set: 0.956 to 0.694; holdout: 1.000 to 0.607. Polish act BM25, main set: 0.997 to 0.730; holdout: 0.972 to 0.875. Faithfulness and refusal did not change. Details: [eval/baseline/rewrite-vs-baseline.md](eval/baseline/rewrite-vs-baseline.md).
- Prompt style, classic against question-first: for Claude the two are equal within noise (for example FastAPI main citation accuracy 0.979 to 0.985). For qwen2.5:7b the new style raised Highway Code main citation accuracy from 0.636 to 0.977 but lowered Docker holdout from 0.833 to 0.708, and the Docker refusal rate fell from 0.917 to 0.833. Details: [eval/baseline/qfirst-vs-classic.md](eval/baseline/qfirst-vs-classic.md).

**Repeat a measurement.** Retrieval, then answers (answers need the `claude` command line tool or a local Ollama model):

```
python -m docsearch eval-retrieval --corpus highway --set main --retriever hybrid
python -m docsearch eval-answers --corpus highway --set main --retriever hybrid --backend claude --gate
```

`--set holdout` selects the holdout set, `--prompt-style question-first` and `--rewrite` switch the two options compared above, and `--judge-backend` / `--judge-model` choose the judge.

## Limits, honestly

- The question sets are small: FastAPI has 40 main and 10 holdout questions, Docker and the Polish act have 12 main and 4 holdout questions each. One question moves a Recall@5 figure by several points on the small sets.
- The stem length of 6 was tuned after seeing the question sets (decision 013), so the BM25 numbers are optimistic.
- Hybrid search with the English embedder is worse than BM25 on Polish, so the Polish demo uses BM25.
- qwen2.5:7b is weak on Polish citations.
- The Polish act is a 2024 snapshot (Dz.U. 2024 poz. 1251) and is not legal advice.
- The Docker demo has no answer model; it shows matching fragments only. Answers need a local run with the `claude` command line tool or a local Ollama model.
- The Highway Code questions were written from the document text before any retrieval was run and were not tuned afterwards, but the sets are small (12 main, 4 holdout, 5 unanswerable). English questions are easier for the English embedder, which is why hybrid works here and fails on the Polish act.
- Uploaded PDFs are only checked by hand so far (16 questions on the Irish book, no frozen question set). Questions that use other words than the document (for example "highway" for "motorway") can still miss with BM25; hybrid search helps, and the wider window of 8 fragments fixed the two misses seen. Scanned PDFs without text are not read (no OCR).
- The live index skips files whose size and modification time did not change; a change that keeps both identical would be missed (decision 035).

## Built with

Built with [spec-forge](https://github.com/SlimFastBart/spec-forge), my own AI coding agent.

## Licence

MIT, see [LICENSE](LICENSE). The demo corpora have their own licences: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
