Review: PASS

I read the brief, the diff and the upload handler in `docsearch/api.py`. I did not run the tests, because the brief makes this review read-only. The 463 passed / 1 skipped result and the 25 passing new tests are the builder's numbers, not mine.

**Scope.** The diff touches only `tests/test_api_edges.py` (new), `docs/DECISIONS.md` and `docs/Reports/034.md`. There is no change to `docsearch/*.py`, `eval/`, `corpus/`, `README.md`, `docs/STATE.md`, `static/index.html` or existing tests. This matches "if there is no bug, there is no production change".

**Acceptance criteria**
1. **Case list.** The report gives a line for every case in the spec, each marked "already tested in <file>" or "added in tests/test_api_edges.py". Where the existing coverage was partial, the report says so. For example, it notes that the existing test does not prove the content-length header was absent, so the new test does.
2. **Nothing outside the uploads folder.** Test 1 runs the four names `../x.md`, `..\x.md`, `/etc/x.md` and `C:\x.md`. It asserts the folder listing is exactly `["x.md"]`. It also asserts the parent directory contains only `up`, and that `tmp_path/x.md` does not exist. This is consistent with `checked_path` (`api.py:188-197`), which takes the last path segment and then checks that the resolved parent is the uploads folder.
3. **Bugs.** The builder found none. Decision 040 says so, and no production change was made.
4. **Suite.** The report says green. The tests use a fake runner and a fake embedder, and no model or network call is visible in the file.

**Spot checks against `api.py`**
- **Name limit.** `UPLOAD_NAME` is `{1,100}` with ASCII-only characters. Test 2 uses a 100-character name (accepted) and a 101-character name (400). That matches, and the Polish-letter 400 in test 5 matches too.
- **Missing content-length.** The handler only rejects early when the header is present, then counts streamed bytes. Test 8 uses a generator body, so the request is chunked. It sends 11 bytes against a limit of 10 and expects 413 with nothing written. It also asserts the header is absent and that exactly 10 bytes are accepted.
- **Behaviours.** The empty, non-PDF and invalid-UTF-8 responses match what the tests expect. Tests 9, 10, 11 and 13 use the real BM25 index through `main(["serve", ...])`.

**Notes (not blocking)**
- Test 9 asserts the exact warning text "no searchable text was found in this file", which ties it to the current wording.
- The `_fake_app` sync stub reports added on its first call and changed after that. Only the real-index test 11 proves the added and changed counts.
- Decision 040 does not list the `no name at all` case under names, but it does list it in its summary line. The numbering of entry 040 follows entry 039.
- Non-ASCII upload names are refused today. Whether to accept them is the owner's call, and the report correctly leaves it open.
