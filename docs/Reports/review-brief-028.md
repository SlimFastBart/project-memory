# Review brief for task 028
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 823adee74d50d8ef575dfffa6902f764bd707628 (git diff 823adee74d50d8ef575dfffa6902f764bd707628...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-028.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md         |  8 +++++
 docs/Reports/028.md       | 21 ++++++++++++
 start-local.ps1           | 87 +++++++++++++++++++++++++++++++++++++++++++++++
 tests/test_start_local.py | 80 +++++++++++++++++++++++++++++++++++++++++++
 4 files changed, 196 insertions(+)
```

## Spec
```
# Task 028: one-click local start script for Windows

Status: todo   Depends on: 027   Model: sonnet   Turns: 60

## Goal
The owner wants to test the finished tool on localhost with a model without remembering a long command. Add a PowerShell script at the repo root that starts the page with all four corpora, uploads switched on, and the best retriever and model options available on the machine, then opens the browser.

## Scope
- start-local.ps1 (new, repo root). Parameters: `-Port` (default 8080), `-UploadsDir` (default "$env:USERPROFILE\project-memory-uploads", created if missing), `-Retriever` (bm25|hybrid, default bm25), `-NoModel` (switch), `-NoBrowser` (switch), `-DryRun` (switch).
  - It builds and runs: `uv run --with numpy --with pypdf` (plus `--with fastembed` when Retriever is hybrid) `python -m docsearch serve --corpora fastapi,docker,ustawa,highway --corpus-root corpus --retriever <r> --uploads-dir <dir> --port <p>` plus `--no-model` when -NoModel is set. It starts in the folder where the script lives (Set-Location $PSScriptRoot).
  - It checks that `uv` is on the PATH; if not, prints one clear line telling to install uv and exits 1.
  - It checks the port: if something already listens on it, prints "port <p> is in use, try -Port <other>" and exits 1 (use Get-NetTCPConnection in a try/catch; if the cmdlet fails, skip the check).
  - It prints the address and which model backends it expects (claude command found? ollama reachable at http://127.0.0.1:11434?) as plain information, and opens http://localhost:<port> unless -NoBrowser (use Start-Process after a short wait until the page answers, at most 60 s).
  - With -DryRun it prints the exact command line it would run and the checks it would do, does not start anything, does not open the browser, exits 0. All real work is skipped under -DryRun, including creating the folder.
  - Plain ASCII in the file, no BOM issues: the script must run under Windows PowerShell 5.1.
- tests/test_start_local.py (new): skips when `powershell` is not found. Runs `powershell -NoProfile -ExecutionPolicy Bypass -File start-local.ps1 -DryRun -Port 8123 -Retriever hybrid -NoBrowser` and asserts exit 0, the output contains "--corpora fastapi,docker,ustawa,highway", "--uploads-dir", "--port 8123", "--with fastembed", and does not contain "--no-model"; with -NoModel the output contains "--no-model"; with the default retriever the output does not contain "fastembed". Also a test that the file contains only ASCII characters.
- docs/DECISIONS.md next entry (context, decision, consequence: Windows only today, the Docker route stays the portable one).

## Do not touch
- eval/, corpus/, docsearch/ (no Python change), README.md (the owner's README text is updated separately), docs/STATE.md, Dockerfile, compose files, existing tests.

## Acceptance criteria
1. `start-local.ps1 -DryRun` prints the command and exits 0 without starting anything or creating the folder.
2. Option combinations behave as in the tests above.
3. Missing uv and busy port are reported with the one-line messages (covered by tests only as far as they can be simulated: for the busy port, open a listening socket in the test on a free port and pass that port; the script must exit 1 and print "in use"; skip this test if Get-NetTCPConnection is unavailable).
4. Existing tests stay green; no network, no model.

## Tests
As listed.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 75s, verify 26s

| N | criterion | test |
|---|-----------|------|
| 1 | `-DryRun` prints the command, exits 0, starts nothing, creates no folder | test_dry_run_hybrid, test_dry_run_creates_no_folder |
| 2 | Option combinations (hybrid, -NoModel, default retriever) | test_dry_run_hybrid, test_dry_run_no_model, test_dry_run_default_retriever_has_no_fastembed; ASCII-only file: test_script_is_ascii |
| 3 | Busy port gives "port <p> is in use, try -Port <other>" and exit 1; missing uv gives one line and exit 1 | busy port: test_busy_port_is_reported (it ran and passed, since uv and Get-NetTCPConnection exist here). Missing uv: no test, it cannot be simulated safely; confirmed only by reading the script. |
| 4 | Existing tests stay green; no network, no model | full suite: 414 passed, 1 skipped (the skip is tests/test_mcp_sdk_client.py, `mcp` is not installed; it is not from this task) |

Changed files: start-local.ps1 (new), tests/test_start_local.py (new), docs/DECISIONS.md (entry 033 appended).

Test result: `uv run --with pytest --with numpy python -m pytest -q` gives 414 passed, 1 skipped.

Left to do:
- The real start was not tried: no server was launched, the browser was not opened, and the 60 s wait for the page was not exercised. The owner should run `.\start-local.ps1` once.
- The missing-uv message is untested.
- The Docker route stays the portable one.
- The spec asks for the "next entry" in docs/DECISIONS.md, but the file already had 028 to 032, so the new entry is numbered 033.
Stats: build 75s, verify 26s

```
