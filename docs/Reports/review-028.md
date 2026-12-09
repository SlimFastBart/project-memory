Review: PASS

**Scope.** The diff touches only the four allowed files: `start-local.ps1`, `tests/test_start_local.py`, `docs/DECISIONS.md` and the report. It leaves `eval/`, `corpus/`, `docsearch/`, `README.md`, `docs/STATE.md`, the Dockerfile and compose files, and the existing tests alone. I only read the files and the diff. I did not run anything, so the test results below come from the report.

**Criteria**
1. **`-DryRun`:** It prints the checks and the exact `uv ...` command line, then calls `exit 0`. That happens before any uv check, folder creation, process start or browser open. `test_dry_run_creates_no_folder` covers the missing folder.
2. **Option combinations:**
   - `--with fastembed` is added only for `-Retriever hybrid`.
   - `--no-model` is added only with `-NoModel`.
   - The command contains `--corpora fastapi,docker,ustawa,highway`, `--corpus-root corpus`, `--uploads-dir` and `--port <p>`.
   - The tests assert each of these, plus an ASCII-only check on the file, and they match the spec.
   - The dry-run output never mentions "fastembed" on the default retriever, so that test is sound.
3. **Errors:**
   - Missing uv prints one line and exits 1.
   - A busy port prints `port <p> is in use, try -Port <other>` and exits 1. This runs inside a try/catch, so it is skipped if the cmdlet fails, as specified.
   - `test_busy_port_is_reported` binds a real listening socket, and it skips when `Get-NetTCPConnection` or `uv` is missing.
   - The report says it ran and passed.
   - The missing-uv case has no test. The spec only requires tests where the case can be simulated, and the report states the gap openly.
4. **Existing tests:** The report gives 414 passed and 1 skipped. The skip is `mcp` not installed, which this task did not cause. The new tests use no network and no model.

**Other checks**
- The script starts with `Set-Location $PSScriptRoot` and creates the uploads folder only on the real path.
- It prints the address and both model backends (`claude` found, ollama at `http://127.0.0.1:11434`) as plain information.
- It waits at most 60 s for the page, exits early if the process dies, and then calls `Start-Process $url`.
- Syntax is 5.1-safe, with no `&&` and no `?.`.
- The DECISIONS entry has context, decision and consequence. It says Windows only today and that the Docker route stays the portable one. Numbering it 033 is correct, since 028 to 032 already existed.

**Non-blocking notes**
- The real start, the browser open and the 60 s wait were never exercised. The report says the owner should run `.\start-local.ps1` once.
- The uv check runs before the port check. The spec does not fix an order, and the busy-port test accounts for it.
