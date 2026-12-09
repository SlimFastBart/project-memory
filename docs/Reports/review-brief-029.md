# Review brief for task 029
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 8c1d9c9ff034eb4b8b7fd48da7f9419dffe41736 (git diff 8c1d9c9ff034eb4b8b7fd48da7f9419dffe41736...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-029.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
Audit: no findings.
## Diff stat
```
 docs/DECISIONS.md                |  16 ++++++
 docs/Reports/029.md              |  24 ++++++++
 docsearch/cli.py                 |  14 +----
 docsearch/corpus.py              |  37 ++++++------
 docsearch/live.py                |  52 +++++++++++++----
 docsearch/vectors.py             |  39 ++++++++++++-
 tests/test_live_fast_sync.py     | 121 +++++++++++++++++++++++++++++++++++++++
 tests/test_vector_cache_model.py |  60 +++++++++++++++++++
 8 files changed, 322 insertions(+), 41 deletions(-)
```

## Spec
```
# Task 029: two known limits - vector cache tied to the model, cheaper live sync

Status: todo   Depends on: 028   Model: sonnet   Turns: 80

## Goal
README "Limits" lists two weaknesses of the current code: (1) the vector cache file is not tied to the embedding model, so a cache built with one model can be silently used with another; (2) the live index re-reads and hashes every file on each sync, which is slow for a large folder (the 13.5 MB PDF is hashed again every time). Fix both without changing results.

## Scope
- docsearch/vectors.py (and wherever the cache .npz is written and read; find it first): the cache stores the model name next to the vectors. When a cache is loaded and its stored model name differs from the requested one, or the cache has no model name (old file), it is NOT used: the vectors are rebuilt, the cache file is overwritten with the new model name, and ONE line is written to stderr: "docsearch: vector cache <file> was built with <old or unknown>, rebuilding for <new>". A matching cache is used silently as today. Old cache files without a model name stay readable (they just trigger one rebuild).
- docsearch/live.py: the manifest entry of each document additionally stores `size` and `mtime_ns` of the file. During sync, a file whose size and mtime_ns equal the manifest values is treated as unchanged WITHOUT reading or hashing it. A file whose size or mtime changed is read and hashed as today (so a touched but identical file is reported unchanged, as today, and its stored mtime is refreshed). Manifests without size/mtime (old state) work: every file is hashed once and the fields are filled in. Deleted and added files are handled as today. SyncReport keeps its fields.
- docs/DECISIONS.md next entry for each of the two (context, decision, consequence; say that the mtime shortcut can miss a change that keeps both size and mtime identical, which is rare and accepted, and that `refresh_docs`/sync could get a "force" option later).
- tests/test_vector_cache_model.py and tests/test_live_fast_sync.py (new).

## Do not touch
- eval/, corpus/, README.md, docs/STATE.md, Dockerfile, compose files, bm25.py, chunking.py, api.py, cli.py (unless an existing signature must pass the model name; then keep it minimal and say so in the decision entry), existing tests except one-line additions.

## Acceptance criteria
1. Cache built for model A and loaded for model A: no stderr line, vectors reused (the embedder fake is not called again).
2. Cache built for model A and loaded for model B: the fake embedder for B is called, the stderr line appears once, the file now stores B, a second load for B is silent.
3. A cache file without a model name triggers exactly one rebuild with "unknown" in the line.
4. Live sync with an unchanged folder: second sync reads no file contents (assert with a monkeypatched reader or hash function that counts calls: 0 calls) and reports nothing changed.
5. Live sync: changing the content of a file (size changes) is detected; changing content while keeping the size but changing mtime is detected; touching a file (new mtime, same bytes) reports unchanged and does not re-embed.
6. A manifest written in the old format (no size/mtime) loads, hashes each file once, and then the next sync hashes none.
7. Added and removed files still show in SyncReport as before. Existing tests stay green; no network, no model.

## Tests
One test per criterion; tests of new behaviour fail before the change; say so in the decision entries.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 128s, verify 26s

| N | criterion | test |
|---|-----------|------|
| 1 | Same model: no stderr, vectors reused | test_same_model_reuses_cache_silently |
| 2 | Other model: rebuild, one stderr line, file stores B, second load silent | test_other_model_rebuilds_once_and_rewrites |
| 3 | No model name: one rebuild, "unknown" in the line | test_cache_without_model_name_rebuilds_once |
| 4 | Unchanged folder: 0 reads, 0 hashes, nothing changed | test_unchanged_folder_reads_nothing |
| 5 | Size change, same-size/new-mtime change detected; touch reports unchanged, no re-embed | test_size_change_mtime_change_and_touch |
| 6 | Old manifest: each file hashed once, then none | test_old_manifest_is_hashed_once |
| 7 | Added/removed in SyncReport; existing tests green | test_added_and_removed_files_are_reported; full run 421 passed, 1 skipped |

Changed files: docsearch/vectors.py, docsearch/live.py, docsearch/corpus.py (added `corpus_files`, `read_document`; needed to read one file at a time), docsearch/cli.py (minimal: passes the model name), docs/DECISIONS.md (034, 035), tests/test_vector_cache_model.py, tests/test_live_fast_sync.py, docs/Reports/029.md.

Tests: `uv run --with pytest --with numpy python -m pytest -q` -> 421 passed, 1 skipped.

Left to do:
- corpus.py and cli.py were outside the listed scope but needed (see decisions 034, 035).
- The skip works within one process only: persisted state has no chunk text, so the first sync after a restart still reads each file once. Persisting chunks would fix that.
- Optional "force" option for refresh_docs/sync.
- README "Limits" still lists both weaknesses (README is off limits here); the owner should update it.
Stats: build 128s, verify 26s

```
