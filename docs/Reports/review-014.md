Review: PASS

**Scope.** The five hard scope findings in the audit table are false alarms.
- `Dockerfile`, `.dockerignore` and `.env.example` are all named in the spec's Scope section.
- `tests/test_compose.py` and `tests/test_dockerfile.py` asserted the old compose file, the old `.dockerignore` lines and the old CMD. They had to be updated. The edits are minimal: the compose tests now read `deploy/docker-compose.full.yml`, and the `.dockerignore` test expects `eval/baseline` and `tests`. DECISIONS entry 017 records this.
- The diff stat shows no change to `eval/`, `corpus/`, `live.py`, `docs/STATE.md` or `static/`. I found no other Do-not-touch violation in the diff.

**Criteria.** I checked each criterion against the diff and the new tests. I did not run the tests, because I am read-only. The report's "326 passed" is the only evidence for a green run.
1. **`models=False`:** `/backends` returns `[]` and `None`. `/ask` returns 503 with the error before any runner call. `test_1_models_false` also checks that the spy recorded no call and that `/search` still works.
2. **Default unchanged:** the `if not models` guards are the only change in `api.py`. `test_2_default_unchanged` covers the default path.
3. **`serve --no-model`:** the new branch skips `_resolve_model` and the runner factory. It prints the search-only line and passes `models=not no_model` to `create_app`. `test_3_serve_no_model` monkeypatches both functions to record calls and asserts that none happened.
4. **`--runner claude`:** `test_4_no_model_ignores_runner` checks the exit code is 0, the app is built, `/ask` returns 503 and no runner was built.
5. **Dockerfile:**
   - The CMD matches the spec exactly.
   - It has `EXPOSE 8000`, `USER app`, a HEALTHCHECK that uses urllib, and `COPY corpus`.
   - It contains no torch, fastembed or ollama.
   - The `--no-deps` install plus `numpy fastapi uvicorn httpx pypdf` matches `pyproject.toml` minus `fastembed`.
   - Grepping the `docsearch` imports shows `fastembed` appears only as an indented, function-level import. That fits a BM25-only run, but it is a static check, not a run.
6. **Compose:** `docker-compose.yml` has one service, `docsearch`, with `8000:8000` and `restart: unless-stopped`. `deploy/docker-compose.full.yml` keeps the old content plus one comment line at the top, and `test_6_compose` checks it still has the `db` service.
7. **`.dockerignore`:** it contains `.git`, `.cache`, `tests`, `eval/baseline`, `docs`, `.env`, `.spec-forge` and `__pycache__`.
8. **Other tests:** the new tests use `TestClient` and an injected uvicorn capture. They need no server, Docker or model.

**Other points**
- `.env.example` has one comment line, as the spec allows.
- DECISIONS entry 017 has context, decision and consequence. It says the new tests fail before the change and that the Docker build was not run.

**Residual risks, not FAIL reasons**
- **Docker build untested:** the report says so itself. Someone should run `docker compose up --build` once.
- **Fails-before claim:** the report did not run the new tests against the old code. The new `models` argument and `--no-model` flag make failure certain.
- **Full compose file:** it must be run with `--project-directory .`. The decision entry notes this.
