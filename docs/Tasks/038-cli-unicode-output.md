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