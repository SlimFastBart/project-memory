Review: PASS

Task 011 meets criteria 1 to 11 on reading the code and tests, and I found no blocking defect. I did not run the tests because the brief forbids it, so criterion 12 ("300 passed") rests on the build report.

## What was checked
- **Scope:** the diff touches only `docsearch/live.py`, `docsearch/cli.py`, the two new test files, `docs/DECISIONS.md` and the report. No file on the "Do not touch" list changed.
- **Sync logic:** only chunks of added or changed documents reach the embedder, in batches of 64, using `chunk_text` and `_normalise`. Unchanged rows are reused. Chunk order follows `load_corpus`.
- **Equivalence:** BM25 is built from all current chunks, and the vector matrix is stacked in the same order from normalised float32 rows. An incremental index therefore matches a fresh build.
- **State loading:** a different `model_name`, a missing or unreadable file, or mismatched ids all lead to a full rebuild. A failure while embedding leaves the previous state untouched, because assignment and saving happen afterwards.
- **CLI:** the output line, exit codes, usage text, corpus resolution and injected embedder match the spec.
- **Tests:** there is one test per criterion 1 to 11, all with fake embedders. The assertions cover what each criterion asks.
- **Decision entry:** entry 014 contains the context, decision and consequence the spec asked for, including the note about tests failing before the change.

## Non-blocking findings
1. **Stale vectors after an interrupted save** (`docsearch/live.py`, `_save_state`). The comment says the old hashes force a new embedding, which holds only if the file still has its new text.
   - Sequence: a file is edited without changing its chunk count, the process stops after `vectors.npz` is written but before `manifest.json`, and the edit is then undone.
   - Result: the old hash matches and the ids match, so the vectors of the edited text are kept for the original text.
   - The window is very narrow. Writing the manifest's removal first, or storing a vector-file checksum in the manifest, would close it; the latter changes the manifest contents the spec fixes.
2. **A change to chunking code also leaves stale vectors.** The report and entry 014 mention only another `max_chars`. If `split_document` or `chunk_text` changes how text is cut or formatted but keeps the same ids, an existing state directory keeps the old vectors. This also affects the `sync` command, until the state directory is deleted.
3. **A named corpus with no folder empties the state** (`docsearch/cli.py`, `sync`). `_select_corpus` does not check that `root/corpus/NAME` exists, and `load_corpus` returns an empty list for a missing folder. Running `sync --corpus ustawa` from the wrong directory would report every document as removed, save an empty state and exit 0. The next correct run would embed everything again.
4. **An extra "changed" rule is not in the decision log.** The spec defines "changed" as a different hash, but the code also treats different chunk ids as changed. The report says so; entry 014 does not state the rule, although CLAUDE.md asks for behaviour decisions to be recorded there.
5. **A new `LiveIndex` returns no results until `sync` is called.** The stored state holds hashes and vectors but no chunk text, so `chunks` starts empty. This is worth remembering when `serve` or `mcp` start using it.

## Not verified
- The test suite was not re-run.
- `sync` has not been run with the real fastembed model, as the report states.
