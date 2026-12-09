# Task 036: README commands are checked against the real command line

Status: todo   Depends on: 035   Model: sonnet   Turns: 60

## Goal
The README shows many commands (`python -m docsearch ...`, `claude mcp add ...`). A reader who copies one must not hit an unknown flag. Add a test that fails when the README names a command or flag the code does not accept.

## Scope
- tests/test_readme_commands.py (new): read README.md, take every line inside a code block that starts with `python -m docsearch` or contains `-m docsearch`, and check that the sub-command (ask, serve, mcp, sync, index-pg, eval-retrieval, eval-answers, eval-injection, report) is one `docsearch.cli.main` handles, and that every `--flag` appears in the usage text of that sub-command (the *_USAGE constants in docsearch/cli.py) or in the source of its function. No model, no network: only read text.
- If the test finds a README command with a wrong flag, fix the README line and say so in the decision entry. Change nothing else in README.md.
- docs/DECISIONS.md: next entry (context, decision, consequence).

## Do not touch
- docsearch/ (production code), eval/, corpus/, docs/STATE.md, Dockerfile, compose files, existing tests.

## Acceptance criteria
1. The test lists the commands it checked (assert at least 8 commands were found, so an empty match cannot pass).
2. A README line with an unknown flag makes the test fail (one test builds a fake README text with `--nonsense` and expects the checker function to report it).
3. The real README passes after any needed README fix.
4. Whole suite green, no network, no model.

## Tests
Criteria 1 and 2 fail before the change (the test file does not exist).

## Risks
Flags written in prose outside code blocks are not checked; say so in the decision.