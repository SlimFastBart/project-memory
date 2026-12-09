# Task 035: force option for sync and refresh_docs

Status: todo   Depends on: 034   Model: sonnet   Turns: 60

## Goal
Decision 035 made `LiveIndex.sync` skip files whose size and mtime did not change, and noted that a change keeping both identical can be missed. Give the user a way out: a `force` option that reads and hashes every file, as sync did before decision 035.

## Scope
- docsearch/live.py: `LiveIndex.sync(root, force=False)`. With `force=True` the size/mtime shortcut is not used: every file is read and hashed. Results (added, changed, removed, SyncReport) are otherwise the same. Default behaviour does not change.
- docsearch/mcp_server.py: the `refresh_docs` tool accepts an optional boolean `force` (inputSchema, default false). A non-boolean value gives an isError result "force must be true or false". The `refresh` callable is called with `force=` only when force is true, so existing callers with `refresh()` keep working.
- docsearch/cli.py: only what is needed so the `mcp --live` refresh passes `force` to `LiveIndex.sync`; `sync` command gets a `--force` flag. Keep the change minimal.
- docs/DECISIONS.md: next entry (context, decision, consequence).
- tests/test_sync_force.py (new).

## Do not touch
- eval/, corpus/, README.md, docs/STATE.md, Dockerfile, compose files, bm25.py, chunking.py, api.py, existing tests except one-line additions.

## Acceptance criteria
1. A file changed so that size and mtime_ns stay identical (test sets the mtime back with os.utime): sync() reports it unchanged, sync(force=True) reports it changed and embeds it.
2. sync(force=True) on an unchanged folder reports nothing changed and embeds 0 chunks (the content hash still decides).
3. `refresh_docs` with `{"force": true}` calls the refresh callable with force=True; without force it is called as before; `{"force": "yes"}` returns isError.
4. tools/list shows the `force` property in the refresh_docs schema.
5. `sync --force` is accepted by the cli and reaches LiveIndex.sync.
6. Whole suite green, no network, no model (fake embedder).

## Tests
Each criterion has a test that fails before the change.

## Risks
The mcp tool schema changes; clients cache tool lists, but the new property is optional.