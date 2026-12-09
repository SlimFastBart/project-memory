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