# Review brief for task 017
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 72f38081cc5cd4d60f3a34ea8a19c4ff49609883 (git diff 72f38081cc5cd4d60f3a34ea8a19c4ff49609883...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-017.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| hard | scope | Dockerfile changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
## Diff stat
```
 Dockerfile                  |   1 +
 README.md                   |  18 ++++
 docker-compose.upload.yml   |  16 ++++
 docs/DECISIONS.md           |  11 +++
 docs/Reports/017.md         |  36 ++++++++
 docsearch/api.py            |  82 +++++++++++++++++-
 docsearch/cli.py            |  32 +++++++-
 docsearch/static/index.html |  74 +++++++++++++++++
 tests/test_upload.py        | 196 ++++++++++++++++++++++++++++++++++++++++++++
 9 files changed, 462 insertions(+), 4 deletions(-)
```

## Spec
```
# Task 017: upload PDF and Markdown files through the page (opt-in)

Status: todo   Depends on: 016   Model: sonnet   Turns: 80

## Goal
A user can add their own PDF or Markdown file in the browser and search it at once, without a rebuild. This is the "add files without rebuild" promise of the project shown on the page. It is off by default, because the public demo must not accept uploads; it is switched on for a local run and in a second compose file.

## Scope
- docsearch/api.py: create_app gets an optional argument uploads: dict | None = None with keys "dir" (Path), "sync" (callable returning an object with added, changed, removed, embedded, reused attributes, as SyncReport from docsearch/live.py) and "max_bytes" (int, default 20 MB). When None (default) the upload endpoints answer 404 as if they did not exist and GET /upload-info answers {"enabled": false}.
  - GET /upload-info returns {"enabled": true, "max_mb": N, "extensions": [".md", ".pdf"]} when enabled.
  - POST /upload accepts one file as multipart/form-data field "file" (add python-multipart only if it is already a dependency; otherwise accept the raw body with the file name in the query parameter name and the header Content-Type application/octet-stream, so no new dependency is needed; choose the raw-body variant). Rules: the name is reduced to its last path component and must match ^[A-Za-z0-9._ -]{1,100}$ after that and end in .md or .pdf (case-insensitive), otherwise 400 {"error": "unsupported file name"}; a body larger than max_bytes gives 413 {"error": "file too large"}; an empty body gives 400; a PDF must start with the bytes %PDF- , otherwise 400 {"error": "not a pdf"}; a .md file must decode as UTF-8, otherwise 400 {"error": "not utf-8"}. The file is written into dir/<name> (an existing name is overwritten) and then sync() is called; the answer is {"ok": true, "name": name, "added": n, "changed": n, "removed": n}. The path is built with pathlib and checked to stay inside dir. The upload must not use the corpus list of task 013: uploaded files form their own corpus "uploads" which is added to /corpora (title "Your uploads", no examples) and searched like the others, using the live index.
  - DELETE /upload?name=NAME removes the file under the same name rules (404 when absent), calls sync(), returns {"ok": true, "removed": n}.
- docsearch/cli.py, command serve: new options `--uploads-dir DIR` and `--max-upload-mb N` (default 20; positive integer). With --uploads-dir the serve command builds a LiveIndex over that directory (state folder = DIR/.state, created if needed; use the same retriever choice as other corpora, bm25 by default), registers it as corpus "uploads" and passes uploads={...} to create_app; sync is LiveIndex.sync(DIR). Without --uploads-dir nothing changes. Works with --corpora and with --no-model. The uploads dir may be empty at start.
- docsearch/static/index.html: when GET /upload-info says enabled, show a small block under the form: a file input (accept ".md,.pdf"), a button "Add file", a status line, and the list of uploaded files with a "Remove" button each (the list comes from GET /search? no: add GET /uploads returning {"files": [names]} when enabled). After an upload the corpus select switches to "uploads". When disabled nothing is shown and no upload call is made. Same look as the rest; no external scripts.
- docker-compose.upload.yml (new): same image, command overridden to serve --corpora fastapi,docker,ustawa --corpus-root corpus --retriever bm25 --no-model --uploads-dir /data/uploads --host 0.0.0.0 --port 8000, a named volume mounted at /data/uploads, port 8080:8000 (so it does not clash with other tools on port 8000). The main docker-compose.yml and the Dockerfile CMD stay unchanged (public demo: no uploads). The Dockerfile may only get `RUN mkdir -p /data/uploads && chown app /data/uploads` if the container user needs it.
- README.md: a short section "Add your own files in the browser" under "Use it on your own files": how to start with docker-compose.upload.yml and with --uploads-dir, the limits (20 MB, .md and .pdf only), and the warning that upload is off in the public demo and must not be exposed to the internet without authentication (there is none).
- tests/test_upload.py (new). docs/DECISIONS.md next entry (context: PDF and Markdown should be addable in the browser; decision: opt-in upload endpoints over the live index, raw-body upload, no new dependency, off by default, no authentication; consequence: a local tool only, must not be exposed publicly; the page part was checked by string assertions).

## Do not touch
- eval/, corpus/ contents, docsearch/live.py, bm25.py, chunking.py, corpus.py, vectors.py, hybrid.py, mcp_server.py, docker-compose.yml, docs/STATE.md.

## Acceptance criteria
Tests use TestClient, tmp_path and a fake sync; no server, no real model.
1. create_app without uploads: POST /upload and DELETE /upload give 404; GET /upload-info gives {"enabled": false}.
2. With uploads: a valid small .md body written to dir, sync called once, answer has ok, name, added/changed/removed numbers from the fake report; GET /uploads lists the name.
3. A real tiny PDF (build bytes starting with %PDF-) is accepted; bytes not starting with %PDF- under .pdf give 400 "not a pdf"; invalid UTF-8 under .md gives 400 "not utf-8"; unsupported extension, a name with "..", slashes or backslashes reduced to the last component and then judged: "../evil.md" is stored as "evil.md" inside dir and nothing is written outside dir; a name like "a$b.md" gives 400.
4. A body over max_bytes gives 413 and writes nothing; an empty body gives 400.
5. DELETE removes the file, calls sync, 404 for a missing name, same name rules.
6. serve --uploads-dir DIR with injected uvicorn capture and fake embedder: returns 0; the app's GET /upload-info is enabled; after POST /upload of a .md file containing a distinctive word, GET /search?q=<word>&corpus=uploads returns that file first (real LiveIndex with bm25, tiny corpus); /corpora lists "uploads" with title "Your uploads".
7. serve --max-upload-mb 0 or abc returns 2 with the usage text.
8. docker-compose.upload.yml parses as YAML, mounts a volume at /data/uploads, contains --uploads-dir and --no-model; docker-compose.yml does not contain "upload".
9. The page source contains "/upload-info", "/upload" , "Add file" and "Remove", and the upload block is guarded by the enabled flag.
10. README contains "docker-compose.upload.yml" and "authentication".
11. Existing tests stay green; no network, no model.

## Tests
One test per criterion in tests/test_upload.py. Tests of new behaviour fail before the change; say so in the decision entry.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 128s, verify 8s

| N | criterion | test |
|---|-----------|------|
| 1 | Without uploads: POST/DELETE /upload give 404, /upload-info gives enabled false | test_1_disabled_by_default |
| 2 | Valid .md is written, sync called once, answer carries the fake report numbers, GET /uploads lists it | test_2_upload_markdown |
| 3 | PDF accepted; "not a pdf"; "not utf-8"; bad extension / "a$b.md" give 400; "../evil.md" becomes evil.md inside dir | test_3_content_and_name_rules |
| 4 | Body over max_bytes gives 413 and writes nothing; empty body gives 400 | test_4_size_and_empty |
| 5 | DELETE removes the file and syncs; 404 when absent; same name rules | test_5_delete |
| 6 | serve --uploads-dir: exit 0, /upload-info enabled, "uploads" corpus titled "Your uploads", uploaded file found first by /search (real LiveIndex, bm25) | test_6_serve_uploads_dir, test_6b_serve_uploads_dir_without_corpora |
| 7 | --max-upload-mb 0 / abc (and -1) return 2 with usage | test_7_bad_max_upload_mb |
| 8 | docker-compose.upload.yml has the volume, --uploads-dir, --no-model; docker-compose.yml has no "upload" | test_8_compose_files (the full YAML branch runs only if PyYAML is installed, otherwise string checks) |
| 9 | Page source has /upload-info, /upload, "Add file", "Remove"; block guarded by the enabled flag | test_9_page_source |
| 10 | README has docker-compose.upload.yml and "authentication" | test_10_readme |
| 11 | Existing tests stay green, no network, no model | full run: 350 passed |

Test command: `uv run --with pytest --with numpy python -m pytest -q` -> 350 passed, 1 warning (httpx deprecation from starlette TestClient).

Changed files:
- docsearch/api.py (uploads argument, /upload-info, /uploads, POST and DELETE /upload)
- docsearch/cli.py (--uploads-dir, --max-upload-mb, "uploads" corpus; a dummy embedder for bm25)
- docsearch/static/index.html (upload block)
- docker-compose.upload.yml (new), Dockerfile (one RUN line for /data/uploads)
- README.md, docs/DECISIONS.md (entry 020)
- tests/test_upload.py (new)

Left to do:
- The "tests fail before the change" claim in decision 020 follows from the code (the argument, endpoints, options and files did not exist); I did not run the new tests against the old code.
- The page script was checked by string assertions only; the owner should try it in a browser (upload, switch to "Your uploads", remove).
- The Docker build and docker-compose.upload.yml were not run (volume ownership for the `app` user is handled by the Dockerfile RUN line, unverified).
- Without --corpora, --uploads-dir registers the normal corpus under its folder name next to "uploads" (the spec did not say; noted in decision 020).
- With bm25 and no injected embedder, the LiveIndex gets a dummy embedder so the no-model image needs no fastembed (also in decision 020).
- No authentication: not to be exposed publicly.
Stats: build 128s, verify 8s

```
