# Review brief for task 035
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 4f54195d1cefe66b4ad3917f1ded96e978e0902b (git diff 4f54195d1cefe66b4ad3917f1ded96e978e0902b...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-035.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| hard | scope | tests/test_mcp_live.py changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
## Diff stat
```
 docs/DECISIONS.md        |   8 +++
 docs/Reports/035.md      |  28 ++++++++++
 docsearch/cli.py         |  14 +++--
 docsearch/live.py        |   5 +-
 docsearch/mcp_server.py  |  20 +++++--
 tests/test_mcp_live.py   |   2 +-
 tests/test_sync_force.py | 138 +++++++++++++++++++++++++++++++++++++++++++++++
 7 files changed, 203 insertions(+), 12 deletions(-)
```

## Spec
```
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
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 85s, verify 29s

| N | criterion | test |
|---|-----------|------|
| 1 | same size and mtime_ns: sync() unchanged, sync(force=True) changed and embedded | tests/test_sync_force.py::test_force_finds_change_with_same_size_and_mtime |
| 2 | force on an unchanged folder: nothing changed, 0 chunks embedded | tests/test_sync_force.py::test_force_on_unchanged_folder_embeds_nothing |
| 3 | refresh_docs `{"force": true}` calls refresh(force=True); without force called as before; `{"force": "yes"}` is isError | tests/test_sync_force.py::test_refresh_docs_force_true_passes_force, ::test_refresh_docs_non_boolean_force_is_error |
| 4 | tools/list shows `force` in the refresh_docs schema | tests/test_sync_force.py::test_tools_list_shows_force_property |
| 5 | `sync --force` accepted and reaches LiveIndex.sync (also the mcp --live refresh) | tests/test_sync_force.py::test_sync_command_force_reaches_live_index, ::test_mcp_live_refresh_passes_force |
| 6 | whole suite green, no network, no model | full run: 470 passed, 1 skipped (fake embedder only) |

## Changed files
- docsearch/live.py: `sync(root, force=False)`
- docsearch/mcp_server.py: `force` in the refresh_docs schema, validation, `refresh(force=True)` only when true
- docsearch/cli.py: `sync --force` (and usage string); the `mcp --live` refresh takes `force`
- docs/DECISIONS.md: entry 041
- tests/test_sync_force.py (new)
- tests/test_mcp_live.py: one line changed (the old assertion that the refresh_docs schema has no properties could not stay true)

## Test result
`uv run --with pytest --with numpy python -m pytest -q`: 470 passed, 1 skipped.

## Left to do
- "Fails before the change" was not demonstrated by a run on the old code; the new tests call the new `force` parameter and schema, so they cannot pass without the change.
- The test_mcp_live.py edit replaces a line rather than adding one; it is the only way the old assertion fits the new schema.
Stats: build 85s, verify 29s

```
