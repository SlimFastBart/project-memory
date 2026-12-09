Review: PASS

Task 008 meets criteria 1–8 as far as reading the code and tests can show. I found no blocking defect. This was read-only: I did not run the tests or the code, so "273 passed" is the builder's figure, not mine.

## Criteria

| N | Result | Evidence |
|---|---|---|
| 1 | met | `pyproject.toml` lists `pypdf`; the local `uv.lock` (git-ignored) has it too |
| 2 | met | `docsearch/corpus.py:54-60` reads `*.pdf`, uses the relative POSIX path and the stem as title, and sorts by path; `test_markdown_and_pdf_are_sorted_by_path` |
| 3 | met | `corpus.py:34-37` builds the specified format; the test compares the exact string |
| 4 | met | `enumerate(pages, 1)` runs before empty pages are skipped, so page numbers stay |
| 5 | met | `corpus.py:31-33` escapes lines starting with `#`; the test checks the chunk headings |
| 6 | met | `test_chunk_carries_the_page` |
| 7 | met | `corpus.py:23-26` and `35-36`; the test covers a textless PDF and `broken.pdf` |
| 8 | met on the report's evidence | The new tests use no server, connection or model; existing tests are unchanged |

## Scope and project rules
- The diff touches only files in scope, plus the task report. Nothing on the "Do not touch" list changed.
- Markdown reading is unchanged.
- Decision 011 has context, decision and consequence, and the last-session line in `STATE.md` is updated.
- The tests build their PDFs in `tmp_path`, so no binary file is committed.
- The `corpus/fastapi` default used by the CLI has no reason to change behaviour: the only PDF I found under `corpus/` is in `corpus/ustawa`.

## Findings (none blocking)

1. **Code fences in page text can give wrong page citations** (`docsearch/corpus.py:31-33`, with `docsearch/chunking.py:27-31`).
   - A PDF line starting with three backticks or `~~~` opens a fence.
   - Until a matching line appears, later `## Page N` headings are treated as body text, so those chunks are cited with an earlier page.
   - The spec asks to escape only `#`, and the report already names this gap.
   - It matters for technical PDFs that contain code samples. A follow-up task should escape these two prefixes as well.

2. **The real corpus PDF has not been run through the new code.**
   - The report says so. The page 24 and 167-page figures come from the spec's own probe.
   - Before ustawa is enabled, check that its chunks carry the right pages and that no line triggers finding 1.

3. **Unreadable PDFs are skipped silently** (`corpus.py:25-26`).
   - This is what the spec asks for.
   - The catch covers any exception, so a user cannot tell why a file is missing from the index. A one-line warning could be considered later.

## Notes
- `eval-retrieval` and `eval-answers` still refuse ustawa (`docsearch/cli.py:114-115`). `cli.py` was out of scope, so this needs its own task, as the report says.
- The commit subject "Job 008" does not follow the rule in `CLAUDE.md` (short imperative subject). It may come from the workflow itself.
- The task 007 text in `STATE.md` still says one test fails. Commits `81d335a` and `698c004` appear to have fixed it. This predates task 008.
