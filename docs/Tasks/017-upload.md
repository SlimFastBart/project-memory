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