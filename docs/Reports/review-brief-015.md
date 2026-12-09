# Review brief for task 015
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: bbf82e93bc4c275a107a5e1015532d5f097f8ef9 (git diff bbf82e93bc4c275a107a5e1015532d5f097f8ef9...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-015.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 README.md              | 116 ++++++++++++++++++++++++++++++++++++++++++++++++-
 THIRD_PARTY_NOTICES.md |  21 +++++++++
 docs/DECISIONS.md      |   8 +++-
 docs/Reports/015.md    |  28 ++++++++++++
 docs/STATE.md          |  30 ++++++++++---
 tests/test_readme.py   | 111 ++++++++++++++++++++++++++++++++++++++++++++++
 6 files changed, 307 insertions(+), 7 deletions(-)
```

## Spec
```
# Task 015: README, third-party notices, repository hygiene

Status: todo   Depends on: 014   Model: sonnet   Turns: 70

## Goal
Make the repository ready to be read by a stranger (a recruiter, an engineer). It stays private until the owner says "publiczne". README in English, honest, with measured numbers copied from the files in eval/baseline and docs/Reports, no invented figures.

## Scope
- README.md (replace the 3-line stub). Sections in this order:
  1. Title "project-memory" and one sentence: search and cited answers over your own Markdown and PDF files, usable by people (web page) and by agents (MCP).
  2. "Quick start": `docker compose up` then open http://localhost:8000 (no model needed: the page shows matching fragments from three demo corpora); note that if port 8000 is taken, change the left side of "8000:8000" in docker-compose.yml.
  3. "Use it on your own files": `python -m docsearch sync --corpus <dir> --state <state-dir>` and `python -m docsearch mcp --live --state <state-dir>` with the two tools search_docs and refresh_docs; a short JSON snippet showing how to register the server in an MCP client config (command + args). Add files, call refresh_docs, no rebuild.
  4. "How it works": heading-aware chunking, BM25 with prefix stemming (decision 013), optional vector search and hybrid (RRF), page-aware PDF hits, citations and refusals, LLM judge. Link to docs/DECISIONS.md.
  5. "Measured results": one table per corpus (FastAPI, Docker, Polish traffic act) taken ONLY from eval/baseline/*.json: Recall@5 and MRR for bm25 and hybrid on the main and holdout question sets, plus the answer metrics (faithfulness, citation accuracy, refusal rate) for the Claude run and the qwen2.5:7b run where files exist. Read the JSON files to get the numbers; if a number is not in a file, leave it out.
  6. "Limits, honestly": small question sets (state the counts from the files); stem length 6 was tuned after seeing the question sets (decision 013); hybrid with the English embedder is worse than BM25 on Polish, so the Polish demo uses BM25; qwen2.5:7b is weak on Polish citations; the Polish act is a 2024 snapshot (Dz.U. 2024 poz. 1251) and not legal advice; the Docker demo has no answer model; the live index re-reads and hashes every file on each sync; the vector cache is not tied to the model (use one cache file per model and corpus).
  7. "Built with": one line: built with spec-forge, my own AI coding agent (no link yet).
  8. "Licence": MIT, see LICENSE, and see THIRD_PARTY_NOTICES.md for the demo corpora.
- THIRD_PARTY_NOTICES.md (new): the three demo corpora with source, licence and what was changed (converted to Markdown, PDF text extracted). FastAPI documentation: MIT licence of the FastAPI project; Docker documentation (Compose and Engine docs): Apache License 2.0; Polish traffic act: an official legal text, not protected by copyright under art. 4 of the Polish act on copyright (ustawa o prawie autorskim i prawach pokrewnych). Take the exact source URLs and file names from corpus/ (look for any manifest, source list or file headers; if a URL is not recorded anywhere, write "source URL: see the commit that added the file" and list the file name). Do not invent URLs or licence text; reference the licence names and the upstream repositories' LICENSE files.
- docs/STATE.md: rewrite fully (it is stale): last session date 2026-12-07, what exists (tasks 001-015, phases 0-5 as in docs/ROADMAP.md), how to run the tests (`uv run --with pytest --with numpy python -m pytest -q`), how to start the demo, the queue (empty), blockers (publication decision pending: the owner decides; Docker build verified once on 2026-12-07 on a Windows PC), and the pointer to the planning documents in Claude Docs: roadmap 58e3da69-b87c-4828-a564-1cd2ee185621, master 07f1d5da-aae7-4bfa-b0fb-664ce016479b. Use only facts present in the repo.
- docs/ROADMAP.md: tick finished items if the file has a checklist; change nothing else.
- docs/DECISIONS.md: next entry (context: repository is meant to be read by strangers; decision: README with measured numbers only from eval/baseline, notices file, STATE rewritten; consequence: numbers in the README must be regenerated by hand when baselines change).
- tests/test_readme.py (new): checks listed below.
- .gitignore: only if something clearly private is missing.

## Do not touch
- Source code under docsearch/, eval/ (any file), corpus/ contents, Dockerfile, docker-compose.yml, LICENSE, tests other than the new file.

## Acceptance criteria
1. README.md contains the section headings listed above (match by the words Quick start, Use it on your own files, How it works, Measured results, Limits, Built with, Licence) and the strings `docker compose up`, `search_docs`, `refresh_docs`, `localhost:8000`, `spec-forge`.
2. Every decimal number in the "Measured results" section of the README (pattern like 0.917) appears in at least one JSON file under eval/baseline (compare to 3 decimals, as the files store them or rounded to 3 decimals).
3. README does not contain the words "TODO", "work in progress", or any absolute local path (`C:\`, `/home/`, `E:\`).
4. THIRD_PARTY_NOTICES.md names all three corpora and the strings "MIT", "Apache" and "art. 4".
5. No file in the repository tracked by git contains the strings `C:\Users`, `barto`, `lumion`, `vostok`, `E:\Godot` outside docs/Reports, docs/DECISIONS.md and docs/STATE.md; for those three locations list the hits in the report, and replace any `C:\Users\barto` path by `<user home>` in docs/STATE.md.
6. docs/STATE.md contains the date 2026-12-07, the two Claude Docs ids, and the words "publication".
7. Existing tests green, 326 plus the new ones; no network, no model.

## Tests
tests/test_readme.py covers 1-4 and 6 (criterion 5 is a scan test over `git ls-files` restricted to the listed strings; skip it gracefully when git is not available). Tests of new behaviour fail before the change; say so in the decision entry.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 123s, verify 8s

| N | criterion | test |
|---|---|---|
| 1 | README has the section headings and required strings | test_readme_has_sections_and_strings, test_readme_sections_in_order |
| 2 | Every decimal in "Measured results" is in a baseline JSON (3 decimals) | test_measured_numbers_come_from_baseline_files |
| 3 | No TODO, "work in progress" or absolute local path in README | test_readme_has_no_placeholders_or_local_paths |
| 4 | THIRD_PARTY_NOTICES.md names three corpora, MIT, Apache, art. 4 | test_notices_name_corpora_and_licences |
| 5 | No private strings in tracked files outside the three locations | test_tracked_files_have_no_private_strings (see note) |
| 6 | STATE.md has the date, both ids, "publication" | test_state_has_date_ids_and_publication |
| 7 | Existing tests green, no network, no model | full run: 333 passed (326 + 7 new) |

## Changed files
README.md, THIRD_PARTY_NOTICES.md (new), docs/STATE.md (rewritten), docs/DECISIONS.md (entry 018), tests/test_readme.py (new), docs/Reports/015.md.

## Test result
`uv run --with pytest --with numpy python -m pytest -q`: 333 passed, 1 warning (httpx/starlette deprecation).

## Notes
- Criterion 5 hits: docs/Reports holds many hits (run-*.log and review-run-*.log contain the local user path and user name; 26 log files); docs/DECISIONS.md and docs/STATE.md have none. Another tracked file, docs/Tasks/015-readme-notices.md, quotes the strings in the specification itself. I may not edit it, so the scan test also skips docs/Tasks (recorded in decision 018). The test file builds the strings in pieces, so it does not match itself. STATE.md had no `C:\Users\barto` path to replace.
- docs/ROADMAP.md does not exist in the repository, so no checklist was ticked and STATE.md points to the roadmap in Claude Docs.
- No source URL is recorded in corpus/ (only the licence files and file contents), so THIRD_PARTY_NOTICES.md says "see the commit that added the files".
- The README lists answer metrics for the retriever whose files exist: hybrid for FastAPI and Docker, bm25 for the Polish act. The Polish hybrid answer files exist too but are left out because the demo uses BM25.
- "Fail before the change" was not run separately; the README was a stub and THIRD_PARTY_NOTICES.md did not exist, so the new tests could not have passed.
- Not done / left: the "Built with" line has no link; publication stays the owner's decision.
Stats: build 123s, verify 8s

```
