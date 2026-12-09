# Review brief for task 012
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 7af91ed155b29b44e0d878f230cbbedec3c13112 (git diff 7af91ed155b29b44e0d878f230cbbedec3c13112...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-012.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md       |   8 ++-
 docs/Reports/012.md     |  28 +++++++++
 docsearch/cli.py        |  46 ++++++++++++++-
 docsearch/mcp_server.py |  37 ++++++++++--
 tests/test_mcp_live.py  | 150 ++++++++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 261 insertions(+), 8 deletions(-)
```

## Spec
```
# Task 012: the MCP server searches any corpus and follows file changes through LiveIndex

Status: todo   Depends on: 011   Model: sonnet   Turns: 70

## Goal
Phase 4 of project-memory: an agent connects to the MCP server, searches any indexed folder (Markdown and PDF, not only FastAPI) and, after a file was added, changed or deleted in that folder, asks the server to refresh with one tool call. The refresh uses LiveIndex from task 011, so only the changed files are embedded and the server does not restart.

## Scope
- docsearch/mcp_server.py:
  - The tool search_docs keeps its name and input schema. Its description becomes generic: "Search the indexed documents (Markdown and PDF) and return the best matching fragments with file path, headings and text. In PDF files a heading of the form 'Page N' gives the page." (the sentence may be shortened, but it must not mention FastAPI).
  - New tool refresh_docs with an empty object input schema {"type": "object", "properties": {}}. It is listed by tools/list and callable only when the server was started with a refresh function; without one, tools/list contains search_docs only and a call to refresh_docs returns the result "unknown tool" with isError true, as for any unknown name.
  - serve(index, stdin, stdout, refresh=None) and handle_message(message, index, refresh=None): refresh is a function without arguments that returns a SyncReport (from docsearch/live.py). A call to refresh_docs returns one text content item `added A changed C removed R embedded E reused U` followed by one line per changed path in the form `+ path`, `~ path`, `- path` for added, changed and removed documents; isError false. If refresh raises an exception the result has isError true and the text "refresh failed: <message>". Calls without refresh behave exactly as before (the existing tests stay valid).
- docsearch/cli.py, command mcp: new options `--live` and `--state DIR`. With --live, --state is required (otherwise print MCP_USAGE and return 2); the retriever is chosen with --retriever as before (bm25, vector or hybrid) and defaults to bm25; --cache and --rerank are refused together with --live (usage, return 2). With --live the command resolves the corpus with _select_corpus and corpus_prefix like the other commands (a corpus name or a folder), builds a LiveIndex with the injected embedder or fastembed_embedder() (model_name "BAAI/bge-small-en-v1.5"), runs one sync before serving (progress and the sync line go to stderr, never to stdout, because stdout carries only JSON-RPC), and calls mcp_serve(index, sys.stdin, sys.stdout, refresh=refresh) where index is a small adapter whose search(query, limit) calls LiveIndex.search(query, limit, retriever) and refresh is a function that runs LiveIndex.sync on the corpus folder. Without --live the command calls mcp_serve(index, sys.stdin, sys.stdout) exactly as today. Update MCP_USAGE.
- tests/test_mcp_live.py (new). tests/test_mcp_server.py may change only the assertions about the text of the tool description.
- docs/DECISIONS.md: append the next entry (context: phase 4, the agent must see files added after the server started; decision: an explicit refresh_docs tool backed by LiveIndex instead of syncing on every search, because sync reads and hashes every file and PDF extraction is slow; consequence: the agent must call refresh_docs after changing files, the server returns the pre-refresh results until then, one process serves one corpus).

## Do not touch
- eval/questions/*.json (frozen), eval/baseline/, the threshold files, docsearch/live.py, docsearch/vectors.py, docsearch/hybrid.py, docsearch/bm25.py, docsearch/chunking.py, docsearch/corpus.py, docsearch/api.py, the prompt rules, the judge, the Ollama runner, docs/STATE.md.

## Acceptance criteria
Tests use a fake embedder (as in tests/test_live_index.py) and temporary folders; no test downloads a model, starts a real server process or opens a connection. A JSON-RPC session is driven through serve() with io.StringIO.
1. tools/list without refresh returns exactly one tool, search_docs, and its description does not contain "FastAPI".
2. tools/list with a refresh function returns search_docs and refresh_docs; refresh_docs has the empty object schema.
3. tools/call refresh_docs with a refresh function that returns a SyncReport(added=["a.md"], changed=["b.md"], removed=["c.md"], embedded=5, reused=7) returns isError false and the text `added 1 changed 1 removed 1 embedded 5 reused 7` followed by the lines `+ a.md`, `~ b.md`, `- c.md`.
4. tools/call refresh_docs when refresh raises ValueError("boom") returns isError true and a text starting with "refresh failed:" and containing "boom"; the server keeps answering the next request.
5. tools/call refresh_docs without a refresh function returns isError true and "unknown tool".
6. End to end through main(["mcp", "--live", "--corpus", folder, "--state", state, "--retriever", "bm25"], mcp_serve=capture, embedder=fake): stderr contains the sync line, stdout is empty before serving, capture receives a refresh keyword argument that is not None. Then a JSON-RPC session over the captured index and refresh: search_docs for a word that exists only in a new file finds nothing; after the file is written into the folder and refresh_docs is called, the same search returns that file first and the refresh text starts with `added 1`; after the file is deleted and refresh_docs is called again, the search finds nothing and the text starts with `added 0 changed 0 removed 1`.
7. `mcp --live` without --state, and `mcp --live --cache x`, each print the usage on stderr and return 2.
8. `mcp` without --live still calls mcp_serve with three positional arguments and no refresh keyword (check with a capture function that accepts only those three).
9. Existing tests stay green; stdout of the JSON-RPC session contains only JSON lines.

## Tests
One test per criterion in tests/test_mcp_live.py. The tests for new behaviour fail before the change (refresh_docs does not exist); say so in the decision entry.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 78s, verify 7s

| N | criterion | test |
|---|-----------|------|
| 1 | tools/list without refresh: only search_docs, no "FastAPI" | test_tools_list_without_refresh |
| 2 | tools/list with refresh: both tools, empty schema | test_tools_list_with_refresh |
| 3 | refresh_docs report text and path lines | test_refresh_reports_changes |
| 4 | refresh raising ValueError: isError, "refresh failed: boom", server goes on | test_refresh_failure_is_reported_and_server_goes_on |
| 5 | refresh_docs without refresh: "unknown tool" | test_refresh_without_function_is_unknown_tool |
| 6 | end to end main(["mcp","--live",...]) add / refresh / delete | test_live_end_to_end |
| 7 | --live without --state, --live with --cache: usage, return 2 | test_live_usage_errors |
| 8 | mcp without --live calls mcp_serve with 3 positional arguments | test_mcp_without_live_has_no_refresh |
| 9 | existing tests green; stdout is JSON lines only | full suite (309 passed); test_session_stdout_is_json_lines |

Changed files:
- docsearch/mcp_server.py
- docsearch/cli.py
- tests/test_mcp_live.py (new)
- docs/DECISIONS.md (entry 015)

tests/test_mcp_server.py was not changed: it makes no assertion about the description text.

Test result: `uv run --with pytest --with numpy python -m pytest -q` gives 309 passed, 1 warning (a httpx deprecation warning). I did not run the new tests against the old code. That they fail before the change follows from refresh_docs and --live not existing, and decision 015 says so.

Left to do: nothing required. The --live path with the real fastembed model was not run (the tests use a fake embedder).
Stats: build 78s, verify 7s

```
