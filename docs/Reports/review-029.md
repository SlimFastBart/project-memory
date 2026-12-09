Review: PASS

I read the diff and the new tests. I did not run the tests, because I'm read-only. The 421 passed / 1 skipped result is the builder's own claim.

**Criteria**
1. Same model, silent reuse. `VectorIndex.load_or_build` in `docsearch/vectors.py` reads the stored `model` key. On a match it loads without printing and without calling the embedder. `test_same_model_reuses_cache_silently` covers it.
2. Different model. It prints exactly one stderr line in the specified wording and rebuilds. It then saves the file with the new name, so a second load is silent. `test_other_model_rebuilds_once_and_rewrites` asserts the exact line, one newline, the stored model, and the silent second load.
3. Cache without a model name. `stored` is `None`, so the line says "unknown" and there is one rebuild. Old files still load, because `save` only adds the key when a name is given. `test_cache_without_model_name_rebuilds_once` covers it.
4. An unchanged folder is skipped when size and `mtime_ns` match the manifest and the in-memory chunks are present. The test monkeypatches `read_document` and `_digest` and asserts 0 reads and 0 hashes, with nothing changed and nothing embedded.
5. Size change, same-size change with new mtime, and touch are all covered. A touch reads the file once, reports unchanged, does not re-embed and refreshes the stored mtime. A following sync reads nothing.
6. Old manifest. Without size/mtime, every file is read and hashed once and the fields are filled in. The next sync reads and hashes none. The test also checks the saved manifest.
7. Added and removed files appear in `SyncReport` as before, and `SyncReport` keeps its fields. The builder reports the full suite green.

The `DECISIONS.md` entries 034 and 035 give context, decision and consequence. They state the accepted same-size-same-mtime miss and the possible future "force" option. They also state that the new tests fail before the change.

**Notes**
- The skip works only within one process. The persisted state holds no chunk text, which BM25 needs, so the first sync after a restart still reads and hashes each file once. The spec did not account for this. The builder disclosed it in the report and in entry 035, and the MCP-server case, which is the main use, benefits fully. It is worth a follow-up task, "persist chunks", which the owner can decide on.
- `corpus.py` was changed (new `corpus_files` and `read_document`; `load_corpus` now uses them with the same results). The spec's do-not-touch list does not include it, and the report says why. `cli.py` was changed minimally to pass the model name, as the spec allows, and entry 034 says so.
- In `load_or_build`, the comment "unreadable cache: rebuilt quietly" is slightly misleading. An unreadable file sets `stored = model_name` and then calls `cls.load`, which only catches `ValueError`. A corrupt zip would therefore still raise, as it did before. This is a nit with no regression.
- README "Limits" still lists both weaknesses. README was off limits, so the owner should update it.

No scope violations. The eval, corpus, README and STATE files are not in the diff stat.
