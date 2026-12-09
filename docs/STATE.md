# State

Last session: 2026-12-08.

## What exists
Tasks 001-029 are done (reports in docs/Reports, decisions in docs/DECISIONS.md):
- Repository started from the docsearch code; demo corpora corpus/fastapi (MIT), corpus/docker (Apache 2.0, without release notes), corpus/ustawa (Prawo o ruchu drogowym, Dz.U. 2024 poz. 1251, a 2024 snapshot); frozen question sets in eval/questions (001-002).
- Evaluation: eval-retrieval and eval-answers by corpus name, judge failures and empty answers counted separately, answer prompt rules, frozen gate thresholds (003-007, decisions 004-010).
- PDF reading with a "## Page N" section per page, page-aware metrics on ustawa (008-009, decisions 011-012).
- BM25 with Unicode words cut to 6 characters (010, decision 013); baselines in eval/baseline measured again.
- Live index (`sync`), MCP server with search_docs and refresh_docs, several corpora in one server, /search without a model, no-model Docker demo (011-014, decisions 014-017).
- README, THIRD_PARTY_NOTICES.md and this file (015, decision 018).
- Search-only page, upload of .md and .pdf, Highway Code corpus with frozen sets, excerpts and highlighting, prompt style option (016-022).
- Robust PDF reading (one bad page no longer drops the file), uploads answer from 8 fragments, prompt style auto, optional question rewrite (off, measured worse: decision 031), MCP ping and test with the official client, start-local.ps1, vector cache tied to the model, live sync skips unchanged files (023-029, decisions 026-035).

The phases 0-5 of the roadmap are covered by these tasks. docs/ROADMAP.md is not in the repository; the roadmap is in Claude Docs (below).

## How to run
- Tests: `uv run --with pytest --with numpy --with pypdf --with mcp python -m pytest -q` (422 passed on 2026-12-08)
- Local with uploads: `.\start-local.ps1` (Windows).`n- Demo: `docker compose up`, then open http://localhost:8000 (BM25 only, no answer model).

## Queue
Empty.

## Blockers
- Owner tests still open: the upload form in the browser, and the MCP server from Claude Code (tried once with the Highway Code corpus, worked).
- Measured and kept as is: prompt style tables in eval/baseline/qfirst-vs-classic.md, rewrite in rewrite-vs-baseline.md.
- The publication decision is pending: the owner decides when the repository becomes public (it stays private until then).
- The Docker build was verified once on 2026-12-07 on a Windows PC.

## Planning documents in Claude Docs
- PROJECT ROADMAP project-memory: 58e3da69-b87c-4828-a564-1cd2ee185621
- PROJECT MASTER project-memory: 07f1d5da-aae7-4bfa-b0fb-664ce016479b
