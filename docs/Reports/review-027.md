Review: PASS

**Verdict.** Every criterion that can be checked by reading the code holds. The SDK test has never been run to a pass. That is a gap in verification, so it does not fail the task.

**Review method.** I read the diff and the files it touches. I did not run anything, because this review is read-only. I did not check the 408 passed / 1 skipped result.

**Criterion 1: ping.**
- `handle_message` now has `if method == "ping": return _ok(id_, {})`. This is what the spec asks for, and no other code in `docsearch/mcp_server.py` changed.
- The two ping tests assert the exact response for an int id and for a string id with `params`. `test_initialized_notification_returns_none` covers the notification case.
- The builder did not run the ping tests against the old code. The decision entry's claim that they fail before the change rests on the old code returning -32601, which is plausible. The report states this openly.

**Criterion 2: SDK test.**
- The file uses `pytest.importorskip("mcp")` and runs the async part through `asyncio.run` inside a normal test function. A 60 s `asyncio.wait_for` covers the whole test.
- The CLI flags in the test match the `mcp` command in `docsearch/cli.py`: `--live`, `--state`, `--retriever` and `--corpus`.
- The test has not passed against a real SDK. Only the skipped side was observed.

**Criterion 3: SDK assertions.** All the Scope assertions are written:
- Server name is `docsearch`.
- Tool names are exactly `{search_docs, refresh_docs}`.
- `search_docs` finds the text of the first file.
- A second `.md` file becomes searchable after `refresh_docs`.
- An empty query gives `isError` True.
- Limit 99 gives `isError` True.
- `send_ping()` succeeds.

The server code backs the error expectations: it rejects an empty query and a limit outside 1 to 10 with `isError` True. One risk remains. A `.md` file added after the server starts must be picked up by the live index on `refresh_docs`. The spec says this was already tried by hand and works.

**Criterion 4: test count.** The report says 3 ping tests and 1 skipped SDK test were added. The diff shows 3 plus 1, which matches. The test uses the bm25 retriever, with no network and no model.

**Do-not-touch and decision entry.**
- No files under `eval/`, `corpus/`, `README.md`, `docs/STATE.md`, Docker files or retrieval code were changed, and no existing tests were edited.
- `pyproject.toml` is unchanged. It has no test or dev extra, only `tracking`, `postgres` and `graph`, so the spec says not to invent one.
- Entry 032 in `docs/DECISIONS.md` has context, decision and consequence. It says the ping tests fail before the change, says `pyproject.toml` was left alone and why, and says no capability was added.

**For the owner.**
1. Run `uv run --with pytest --with numpy --with mcp python -m pytest -q tests/test_mcp_sdk_client.py`. This is the one unverified item. It would also catch any detail of the SDK's result shape that differs from what the test assumes.
2. Optionally confirm that the ping tests fail on the pre-change code, to back the claim in the decision entry.
