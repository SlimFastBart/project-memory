# Task 027: MCP server answers ping and is tested with the official client

Status: todo   Depends on: 026   Model: sonnet   Turns: 60

## Goal
The hand-written MCP server (docsearch/mcp_server.py) was tried with the official `mcp` Python SDK client over stdio: initialize, tools/list, search_docs, refresh_docs (a new file is found at once) and the error results all work. One gap: `ping` answers "Method not found", while the MCP specification says a receiver must answer ping promptly with an empty result. Real clients use ping as a health check. The existing tests only use hand-made JSON lines, so a protocol slip would not be caught. Add the fix and a test with the real SDK client.

## Scope
- docsearch/mcp_server.py: in handle_message, method "ping" (with an id) returns `_ok(id_, {})`. Notifications (no id) stay ignored. Nothing else changes: no new capabilities, "resources/list" and "prompts/list" still answer -32601 (the server does not declare those capabilities).
- tests/test_mcp_ping.py (new): handle_message ping returns {"jsonrpc":"2.0","id":..,"result":{}}; ping without params works; a notification "notifications/initialized" returns None.
- tests/test_mcp_sdk_client.py (new): uses `pytest.importorskip("mcp")`. Starts `sys.executable -m docsearch mcp --live --state <tmp>/state --retriever bm25 --corpus <tmp>/docs` as a stdio server with the SDK (`mcp.client.stdio.stdio_client`, `ClientSession`), in a tmp dir with one small .md file; asserts: initialize gives server name "docsearch"; tool names are exactly {"search_docs","refresh_docs"}; search_docs finds the text of the file; writing a second .md file and calling refresh_docs makes it searchable; an empty query gives is_error True; limit 99 gives is_error True; `send_ping()` succeeds. Run the async part with asyncio.run inside a normal test function (no pytest-asyncio needed). Use a 60 s timeout for the whole test so a hang fails instead of blocking. The test needs no network and no model (bm25 retriever).
- pyproject.toml: if a test or dev extra exists, add `mcp` to it; otherwise do not invent one, the test skips without the package. Say in the decision entry what you did.
- docs/DECISIONS.md next entry (context: the gap and how it was found; decision: ping returns an empty result, SDK client test added and skipped when the SDK is missing; consequence: protocol regressions are caught by the real client when the SDK is installed; no new capability was added).

## Do not touch
- eval/, corpus/, README.md, docs/STATE.md, Dockerfile, compose files, retrieval code, existing tests except one-line additions.

## Acceptance criteria
1. ping returns an empty result with the same id; the existing tests stay green.
2. The SDK test passes where `mcp` is installed (run it with `uv run --with mcp`) and is reported as skipped otherwise.
3. All other assertions in the SDK test hold as listed in Scope.
4. Total test count grows by the new tests; no network, no model.

## Tests
As listed. The ping tests fail before the change; say so in the decision entry.