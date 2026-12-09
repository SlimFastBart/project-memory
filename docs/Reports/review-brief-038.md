# Review brief for task 038
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: f2d6843c5ab7de0be93d4a2dcdf8c4c122c31615 (git diff f2d6843c5ab7de0be93d4a2dcdf8c4c122c31615...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-038.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md                |  8 ++++++++
 docs/Reports/038.md              | 21 +++++++++++++++++++++
 docsearch/cli.py                 | 10 +++++++++-
 tests/test_cli_unicode_output.py | 39 +++++++++++++++++++++++++++++++++++++++
 4 files changed, 77 insertions(+), 1 deletion(-)
```

## Spec
```
# Task 038: the command line does not crash on non-Latin answers

Status: todo   Depends on: 037   Model: sonnet   Turns: 50

## Goal
`python -m docsearch ask --backend ollama --model qwen2.5:7b` on a Windows console with code page 1250 crashes with UnicodeEncodeError when the local model answers in Chinese. A model answer must never crash the command.

## Scope
- docsearch/cli.py: where `ask` (and any other sub-command that prints a model answer) writes to `out`, make the write safe: if the stream encoding cannot encode the text, replace the unencodable characters (`errors="replace"`) instead of raising. Do not change the answer text itself in the API or in files; only the console write.
- tests/test_cli_unicode_output.py (new): run `main` with a fake runner that returns `"我不知道基于这些文档。"` and an `out` stream whose encoding is cp1250 (io.TextIOWrapper over BytesIO, encoding="cp1250"); expect exit code 0 and no exception, and the text with replacement marks.
- docs/DECISIONS.md: next entry. State plainly that the refusal drifting into Chinese on qwen2.5:7b is a model behaviour that is NOT fixed here; it goes to the roadmap as a measured item.

## Do not touch
- docsearch/ask.py prompts, eval/, corpus/, docs/STATE.md, existing tests.

## Acceptance criteria
1. The new test fails before the change (UnicodeEncodeError) and passes after it.
2. Output for plain ASCII and Polish answers is byte-identical to before.
3. Whole suite green, no network, no model.

## Tests
Criterion 1 is the failing-first test.

## Risks
Other print calls in cli.py may have the same problem; list any found in the decision, fix only model-answer output.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 91s, verify 53s

| N | criterion | test |
|---|-----------|------|
| 1 | New test fails before the change (UnicodeEncodeError) and passes after it | `tests/test_cli_unicode_output.py::test_chinese_answer_on_cp1250_console_does_not_crash` (run with the fix disabled: failed with UnicodeEncodeError; with the fix: passes) |
| 2 | ASCII and Polish output byte-identical to before | `test_polish_answer_on_cp1250_is_unchanged`, `test_ascii_answer_is_unchanged` (text that the stream can encode is returned unchanged) |
| 3 | Whole suite green, no network, no model | full run: 480 passed, 1 skipped (fake runners only) |

Changed files:
- docsearch/cli.py (`_console_safe`, used for the `ask` answer only)
- tests/test_cli_unicode_output.py (new)
- docs/DECISIONS.md (entry 044)

Test result: `uv run --with pytest --with numpy python -m pytest -q` gives 480 passed, 1 skipped.

Left to do:
- The refusal drifting into Chinese on qwen2.5:7b is a model behaviour, not fixed; it needs a measured roadmap item (noted in decision 044).
- Other prints that could hit the same error with non-cp1250 text from files (Sources lines, Leaked/Missed ids, report path) are listed in decision 044 and left unchanged.
Stats: build 91s, verify 53s

```
