# Task 014: no-model mode and a docker compose demo with three corpora

Status: todo   Depends on: 013   Model: sonnet   Turns: 80

## Goal
`docker compose up` must start a demo that needs no language model: one container, three corpora (FastAPI, Docker, Polish traffic act), BM25 retrieval, the page shows matching fragments. Today /backends always lists model options, so the page of task 013 would never fall back to /search. This task adds the no-model mode and replaces the old single-corpus compose setup.

## Scope
- docsearch/api.py: create_app gets an optional argument models: bool = True. With models=False, GET /backends returns {"options": [], "default": null}, and POST /ask answers status 503 with {"error": "no answer model is available"} without calling any runner. Default behaviour is unchanged.
- docsearch/cli.py, command serve: new flag `--no-model` (no value). It implies the fake runner is never used for answers: the app is built with models=False, no backend or model is resolved and no runner is created (so neither the claude CLI nor Ollama is touched). It may be combined with --corpora and --retriever. Update SERVE_USAGE. Print "docsearch serve: no answer model, search only".
- Dockerfile: keep python:3.12-slim; install the package with the extras needed for BM25 only (check pyproject.toml; no torch, no fastembed, no model download); copy corpus/ into the image at /app/corpus; non-root user; EXPOSE 8000; CMD ["python","-m","docsearch","serve","--corpora","fastapi,docker,ustawa","--corpus-root","corpus","--retriever","bm25","--no-model","--host","0.0.0.0","--port","8000"]. Add a HEALTHCHECK that calls /health with python urllib.
- .dockerignore (new): .git, .cache, __pycache__, eval/baseline, docs, tests, .env, .spec-forge.
- docker-compose.yml: replace the old content by one service `docsearch` built from the Dockerfile, port 8000:8000, restart unless-stopped. Remove the db (pgvector), prometheus and grafana services from this file. Move the old file to deploy/docker-compose.full.yml unchanged so nothing is lost, and add one comment line at its top saying it is the old single-corpus setup with pgvector and monitoring.
- .env.example: keep only variables the new compose file uses (probably none: then the file says so in one comment line).
- tests/test_no_model.py (new), tests/test_docker_files.py (new): string and structure checks only (no docker daemon in tests).
- docs/DECISIONS.md: next entry (context: demo without model; decision: --no-model, BM25 in the image, old compose moved; consequence: the image does not contain embedders or the answer path, answers need a local run with --runner claude or ollama; Docker build was not run in tests).

## Do not touch
- eval/, threshold files, docsearch/live.py, mcp_server.py, vectors.py, hybrid.py, bm25.py, chunking.py, corpus.py, promtext.py, static/index.html, docs/STATE.md, corpus/ contents.

## Acceptance criteria
1. create_app(..., models=False): GET /backends returns empty options and null default; POST /ask gives 503 with the error and the fake runner records no call; GET /search still works.
2. Default create_app: /backends and /ask unchanged (existing tests green).
3. serve --no-model --corpora a,b (tiny corpora, injected uvicorn capture): returns 0, prints the search-only line, the app answers /backends with empty options, no runner is built (a runner factory injected or monkeypatched is never called).
4. serve --no-model with --runner claude is accepted and ignores the runner.
5. Dockerfile text: contains the CMD with --no-model and --retriever bm25, EXPOSE 8000, a USER line other than root, a HEALTHCHECK, COPY of corpus, and no mention of torch, fastembed or ollama install.
6. docker-compose.yml parses as YAML, has exactly one service docsearch with ports containing "8000:8000" and no db, prometheus or grafana; deploy/docker-compose.full.yml exists and still has the db service.
7. .dockerignore contains .git, .cache, tests.
8. Existing tests stay green; no test starts a server, needs docker or calls a model.

## Tests
One test per criterion. Tests of new behaviour fail before the change; say so in the decision entry.