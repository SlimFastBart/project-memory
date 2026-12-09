Review: PASS

**Spec and scope**
- All acceptance criteria 1–11 are implemented and have a matching test. The report shows the full run green with 350 passed.
- None of the "Do not touch" files changed: `eval/`, `corpus/`, `live.py`, `docker-compose.yml` and `docs/STATE.md` have no diff.
- The audit's hard "scope" finding on `Dockerfile` is a false positive. The spec explicitly allows exactly one line, `RUN mkdir -p /data/uploads && chown app /data/uploads`, and that is the line that was added. `CMD` is unchanged.

**Code checks**
- `api.py`:
  - With `uploads=None`, `/upload`, `/uploads` and DELETE give 404, and `/upload-info` gives `{"enabled": false}`.
  - The upload name is reduced to its last component by splitting on both `/` and `\`. It is then matched against `[A-Za-z0-9._ -]{1,100}` and checked for a `.md` or `.pdf` extension.
  - The resolved path must have `dir` as its parent, so nothing is written outside `dir`.
  - The body is read as a raw stream. Both the declared `Content-Length` and the running size are checked against `max_bytes`, which gives 413.
  - An empty body gives 400. A PDF must start with `%PDF-`, and a `.md` file must decode as UTF-8.
  - After a write or delete, `sync()` is called and the report counts are returned.
  - No new dependency was added.
- `cli.py`:
  - `--uploads-dir` and `--max-upload-mb` are parsed, and the latter uses `_max_chars`, which rejects values below 1 and non-integers.
  - It builds a `LiveIndex` with state in `DIR/.state`, registers the corpus `"uploads"` titled "Your uploads" with no examples, and passes `uploads=` to `create_app`.
  - Without `--uploads-dir` behaviour is unchanged.
- `index.html`:
  - The upload block is `hidden` by default and shown only when `/upload-info` reports enabled, so no upload call is made otherwise.
  - It has the file input with `accept`, an "Add file" button, a status line, and the file list with a "Remove" button per file.
  - After a successful upload it switches the corpus select to "uploads".
  - It uses no external scripts, and `corpusSelect` and `applyCorpus` already exist.
- `docker-compose.upload.yml` matches the spec: the command, the named volume at `/data/uploads`, and port 8080:8000.
- The README section and decision entry 020 cover the required points, including the no-authentication warning and that the page was checked by string assertions only.

**Notes, none of them a FAIL reason**
- The `-> None` / `Without --corpora` behaviour is a choice the spec did not cover. In that case `--uploads-dir` registers the normal corpus under its folder name next to "uploads". It is recorded in decision 020.
- With bm25 and no injected embedder, the `LiveIndex` gets a dummy embedder. This is a small unrequested addition, but it is needed for the no-model image and is documented.
- The "tests fail before the change" claim was not run against the old code, as the report says. It follows from the fact that the endpoints, options and files did not exist.
- I did not run the tests; the brief allows only reading. I relied on the report's 350 passed.
- The Docker build and the browser behaviour of the page script are unverified. They are open for the owner: try an upload, the switch to "Your uploads", and Remove in a browser, and check volume ownership for the `app` user.
