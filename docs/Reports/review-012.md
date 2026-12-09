Review: PASS

I checked the diff against each spec criterion by reading the code and tests. I did not run anything, because the review is read-only. The report's 309 passing tests were not re-run.

**Scope**
- Only the five expected files changed. None of the "do not touch" files appear in the diff.
- `tests/test_mcp_server.py` is untouched. The report says it makes no assertion about the description text, so no change was needed.
- Decision 015 follows 014. It has the context, decision and consequence the spec asks for, and it says the new tests fail before the change.

**`docsearch/mcp_server.py`**
- `search_docs` keeps its name and input schema. The new description says nothing about FastAPI and includes the "Page N" sentence.
- `refresh_docs` is added with the empty object schema. It appears in `tools/list` only when `refresh` is given. Without `refresh`, a call to it falls through to "unknown tool" with `isError` true.
- A call returns one text item: the `added A changed C removed R embedded E reused U` line, then `+`, `~` and `-` lines. If `refresh` raises, the result is `isError` true with "refresh failed: <message>".
- `serve` and `handle_message` take `refresh=None`, so calls without it behave as before.

**`docsearch/cli.py`**
- `--live` and `--state` are added.
- `--live` without `--state`, or with `--cache` or `--rerank`, prints `MCP_USAGE` on stderr and returns 2.
- The corpus is resolved with `_select_corpus` and `corpus_prefix`. The index uses the injected embedder or `fastembed_embedder()`, with model `BAAI/bge-small-en-v1.5`.
- One sync runs before serving. The progress line and the sync line go to stderr only.
- `mcp_serve` is called with `refresh=refresh`. The adapter calls `LiveIndex.search(query, limit, retriever)`, and `refresh` runs `LiveIndex.sync` on the corpus folder.
- Without `--live` the call is still `mcp_serve(index, stdin, stdout)` with three positional arguments.
- `MCP_USAGE` is updated.
- A `root` parameter was added to `mcp()` and `main` passes it through. This is needed to resolve a corpus name, and it is a small change.

**Criteria 1–9**
- Criteria 1–5 are covered one-to-one by tests that check exactly what the spec states.
- Criterion 6: `test_live_end_to_end` covers the sync line on stderr, empty stdout before serving, and a non-None `refresh` keyword argument. It then runs the full cycle of a search finding nothing, a file added and refreshed so the search finds `new.md` first, and the file deleted so the report starts `added 0 changed 0 removed 1`.
- Criterion 7 is covered by `test_live_usage_errors`. The `--cache` case includes `--state`, so it tests the cache refusal on its own.
- Criterion 8 uses a three-argument capture function, so any extra keyword would raise.
- Criterion 9: the report states 309 passed, and `test_session_stdout_is_json_lines` checks that stdout is JSON lines only.

**Minor notes (not blockers)**
- The new tests were not run against the old code. The report admits this, and it follows directly from `refresh_docs` and `--live` not existing.
- The real fastembed path with `--live` was not exercised. The spec forbids model downloads in tests.
- The audit reported no findings.
