Review: PASS

**Spec check**
- **Scope, `docsearch/cli.py`:** `_console_safe(text, out)` encodes with the stream's encoding using `errors="replace"` and decodes back. It is applied at the only place a model answer is printed, `docsearch/cli.py:1022`. I grepped every `print` in the file. The other prints show metrics, ids, paths and Sources lines, not model answers, so nothing is missed. A stream with no `encoding` (such as `io.StringIO`) is returned unchanged. The answer in the API and in files is not touched.
- **Scope, new test file:** `tests/test_cli_unicode_output.py` follows the spec. It uses a fake runner and a `TextIOWrapper` over `BytesIO` with cp1250. For the Chinese answer it asserts exit code 0, `?` replacement marks, and that Sources still prints.
- **Scope, `docs/DECISIONS.md`:** entry 044 states plainly that the Chinese refusal on qwen2.5:7b is a model behaviour, is not fixed here, and goes to the roadmap as a measured item. It also lists the other cli.py prints that could hit the same error (Sources lines, Leaked and Missed ids, report path).
- **Do not touch:** the diff stat shows only `cli.py`, the new test, `DECISIONS.md` and the report. Nothing under `ask.py`, `eval/`, `corpus/`, `STATE.md` or the existing tests changed.

**Acceptance criteria**
1. The new test is the failing-first test. The report says it was run with the fix disabled and raised UnicodeEncodeError. The old code, `print(reply.answer, file=out)` to a cp1250 wrapper, would raise it. I did not re-run it, since this review is read-only.
2. Text the stream can encode round-trips unchanged, and the Polish and ASCII tests assert exactly that. Output for those answers is therefore byte-identical.
3. The report gives 480 passed, 1 skipped, using fake runners only. I did not re-run the suite.

**Minor notes, not blocking**
- A stream configured with a non-strict error handler, such as `backslashreplace`, would get `?` instead of its own escapes. That is harmless here.
- `CLAUDE.md` asks for a failing-before test, and the report evidences it by disabling the fix.
