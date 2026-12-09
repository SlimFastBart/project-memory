Review: PASS

Every criterion that can be checked passes. I could not run the tests or any script, so the 333-passed result is the report's own number and I did not reproduce it.

**Checks I did myself (read-only):**
- **Criterion 1:** `README.md` has all eight sections in the required order. It contains `docker compose up`, `search_docs`, `refresh_docs`, `localhost:8000` and `spec-forge`, and the port 8000 note and the MCP JSON snippet are present.
- **Criterion 2:** I spot-checked the less obvious numbers in "Measured results" against `eval/baseline/*.json`. These include the Polish hybrid figures (0.276, 0.238) and the qwen answer figures (0.378, 0.033, 0.097, 0.866, 0.737). Each appears in at least one JSON file. The question counts (40/10 for FastAPI, 12/4 for Docker and the Polish act) are stated. I did not check every figure.
- **Criterion 3:** the README has no TODO, "work in progress" or absolute local path.
- **Criterion 4:** `THIRD_PARTY_NOTICES.md` names all three corpora, MIT, Apache 2.0 and art. 4. It records no source URLs, writes "see the commit that added the files" instead, and invents no licence text.
- **Criterion 5:** a search of the repository, excluding `docs/Reports`, `docs/Tasks` and the test file, found no hits for `barto`, `lumion`, `vostok`, `C:\Users` or `E:\Godot`. The report says `docs/DECISIONS.md` and `docs/STATE.md` have no hits either.
- **Criterion 6:** `docs/STATE.md` has the date 2026-12-07, both Claude Docs ids and the word "publication". It also covers the queue, the blockers and the test and demo commands, and it uses only repo facts.
- **Decision entry:** `docs/DECISIONS.md` has entry 018 with context, decision and consequence, including the "hand-regenerate numbers" note and the statement that the new tests fail before the change.
- **Scope:** `docs/ROADMAP.md` does not exist, so nothing was ticked, which matches the spec's "if the file has a checklist". `docsearch/`, `eval/`, `corpus/`, the Dockerfile and compose file, `LICENSE` and the other tests are untouched.
- **Commands:** the README's `mcp --live --state <state-dir> --corpus <dir>` uses flags that `docsearch/cli.py` accepts. The README adds `--corpus` to the command in the spec, which is consistent with the code.

**Deviations, all acceptable:**
- The scan test also skips `docs/Tasks`, because the frozen task spec quotes the forbidden strings and the builder was not allowed to edit it. The skip is recorded in decision 018.
- The README gives answer metrics for bm25 on the Polish act, which matches the "Polish demo uses BM25" statement.
- "Fail before the change" was argued rather than run. That is reasonable here, since the README was a stub and the notices file did not exist.

**Open for the owner (not a FAIL reason):** publication ("publiczne"), and the "Built with" link.
