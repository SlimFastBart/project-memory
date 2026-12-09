Review: PASS

I read the spec, report and diff. I didn't run the tests; the report says 426 passed and 1 skipped, which I haven't re-checked.

**Criteria**
1. **Both strings present: met.** `docsearch/static/index.html` contains "No files uploaded yet. Choose a file above and press Add file." and "Press Add file to upload ". `test_message_strings_present` asserts both.
2. **Empty uploads returns before any fetch: met.** `ask()` checks `corpusSelect.value === "uploads" && uploadCount === 0` first, ahead of `button.disabled`, `search(question)` and the `/ask` fetch.
   - The Enter key and the Ask button both go through `ask()` (lines 173 and 595).
   - The retry button also goes through `ask()` (line 345), so it gets the same check.
   - The message uses the `meta` class, which is the existing neutral note style, and not the refusal style.
   - `test_empty_uploads_check_returns_before_any_fetch` and `test_empty_message_is_neutral_not_refusal` assert this against the script text.
3. **File name only through textContent: met.** The hint is built with `uploadStatus.textContent` and `f.name`. The page has no `innerHTML`, and the test checks that.
4. **Existing tests green, new ones added: met.** The diff touches no existing tests. It adds 5 new tests and uses no new tool or dependency.

**Rule B**
- The hint appears on the file input's `change` event.
- A successful upload clears the file input and writes "Added …".
- Clearing the choice restores the info text.
- `ask()` never touches `uploadStatus`, so the hint stays when Ask runs, and `test_hint_follows_file_choice_and_ask_keeps_it` asserts this.
- When the corpus is "uploads" and empty, rule A fires and the hint stays visible.

**Uploads count**
- `uploadCount` stays `null` until `/uploads` has been read. If that read fails, Ask works as before, and DECISIONS.md says so.
- It is updated in `refreshUploads` and bumped after a successful upload, so removing the last file makes Ask show the empty message again.

**Scope**
- Only `index.html`, the new test file, `docs/DECISIONS.md` (entry 036) and the report changed.
- `eval/`, `corpus/`, `docsearch/*.py` and `README.md` are untouched.
- The decision entry has context, decision and consequence. It says the new-behaviour tests fail before the change and that a server-side message was considered and left out.

**Notes, none blocking**
- The report says the tests were not run against the old page. The "fails before" claim holds by construction, since the strings and `uploadCount` did not exist.
- Behaviour was checked by source-string tests only, not in a browser. The owner should try it once: choose a file without pressing Add file, then ask on empty uploads.
- After a Remove, the status line shows "Removed x" even if a file is still chosen. The hint comes back on the next file change. The spec doesn't cover this and it's cosmetic.
- The audit table reported no findings.
