# Task 011: a live index that adds, changes and removes single files without re-embedding the rest

Status: todo   Depends on: 010   Model: sonnet   Turns: 70

## Goal
Phase 3 of project-memory: a user adds, edits or deletes one file in the corpus folder and the index follows without a full rebuild. Embedding is the slow part, so only chunks of added or changed files may be embedded; the vectors of unchanged files are reused. The result of searching an incrementally synced index must be identical to searching an index built from scratch on the same folder.

## Scope
- docsearch/live.py (new). Contents:
  - dataclass SyncReport with fields added, changed, removed (each a sorted list of document paths), embedded (int, number of chunks sent to the embedder) and reused (int, number of chunks whose stored vector was kept).
  - class LiveIndex(embedder, model_name, state_dir=None, prefix="", max_chars=1200).
  - LiveIndex.sync(root) -> SyncReport: loads the documents with load_corpus(root, prefix=prefix); compares each document with the stored state by path and by the sha256 of its text; a path not in the state is added, a path with another hash is changed, a stored path that is no longer loaded is removed. Only chunks of added and changed documents are passed to the embedder, in batches as VectorIndex does (chunk_text(chunk) as the text, rows normalised with _normalise). Chunks come from chunk_corpus / split_document with max_chars. When state_dir is given the state is saved after every sync: manifest.json (model_name and, per document path, its hash and its chunk ids) and vectors.npz (ids and matrix). A new LiveIndex with the same state_dir starts from that state. If the stored model_name differs from model_name, or a state file is missing, unreadable or inconsistent (ids in the manifest and in vectors.npz do not match), the state is ignored and every document counts as added.
  - LiveIndex.search(query, limit=5, retriever="hybrid") for retriever in "bm25", "vector", "hybrid": it builds Bm25Index on all current chunks, a VectorIndex over the stored rows without calling the embedder for documents (build the object the way VectorIndex.load does), and HybridIndex from both, in the order of the current chunks (documents sorted by path, as load_corpus returns them). The query is embedded by the embedder as usual.
  - LiveIndex.chunks: the current chunks.
- docsearch/cli.py: new command `sync` with usage `python -m docsearch sync --corpus NAME|DIR --state DIR`; it resolves the corpus with _select_corpus and corpus_prefix like the other commands, uses the injected embedder when one is given (the same way eval-retrieval does) and otherwise fastembed_embedder() with model_name "BAAI/bge-small-en-v1.5", and prints one line: `added A changed C removed R embedded E reused U in S.S s` (A, C, R, E, U integers, S.S seconds with one decimal). Exit code 0; a missing --corpus or --state prints the usage and returns 2 (follow how the other commands report bad arguments). Add the command to the usage text.
- tests/test_live_index.py (new), tests/test_cli_sync.py (new).
- docs/DECISIONS.md: append the next entry (context: phase 3, adding a file must not rebuild the index; decision: LiveIndex with a manifest of document hashes and stored vectors, only added and changed documents are embedded, BM25 is rebuilt from all chunks on every sync because it is cheap and its statistics are global; consequence: sync still reads and hashes every file in the folder (PDF text is extracted each time), the existing --cache vectors file is unchanged and still not tied to a model, serve and mcp do not use LiveIndex yet).

## Do not touch
- eval/questions/*.json (frozen), eval/baseline/, the threshold files, docsearch/vectors.py, docsearch/hybrid.py, docsearch/bm25.py, docsearch/chunking.py, docsearch/corpus.py, docsearch/api.py, docsearch/mcp_server.py, the prompt rules, the judge, the Ollama runner, docs/STATE.md.

## Acceptance criteria
Tests use a fake embedder (a deterministic function of the text, for example a normalised vector of character counts) that counts the texts it is given; no test downloads a model or opens a connection.
1. First sync on a folder with three Markdown files (each long enough for at least two chunks at a small max_chars): report.added lists the three paths, changed and removed are empty, embedded equals the number of chunks of the three files, reused is 0; with state_dir given, manifest.json and vectors.npz exist.
2. A second sync of the unchanged folder: added, changed and removed are empty, embedded is 0, reused equals the total chunk count, and the fake embedder received no text.
3. After adding a fourth file: report.added is exactly that path, embedded equals the chunk count of that file, reused equals the chunk count of the other three; the embedder received only the texts of that file's chunks.
4. After editing one file (new text): report.changed is exactly that path, embedded equals its new chunk count, and search with retriever "bm25" for a word that exists only in the old text returns no chunk of that file, while a word that exists only in the new text returns it first.
5. After deleting one file: report.removed is exactly that path, embedded is 0, and no search result of any retriever has that doc_path.
6. Equivalence: after the sequence add, edit, delete, the incrementally synced index and a new LiveIndex built by a first sync on the final folder return the same chunk ids with scores equal within 1e-6 for at least three queries and for each of the retrievers "bm25", "vector" and "hybrid".
7. Persistence: a new LiveIndex with the same state_dir and a counting embedder, synced on an unchanged folder, reports embedded 0 and the embedder received no document text (the query embedding in search is allowed).
8. A different model_name with the same state_dir: every document is reported as added and embedded equals the total chunk count.
9. A damaged state (manifest.json with invalid JSON, or vectors.npz deleted): sync does not raise and rebuilds everything (every document added).
10. With prefix "x/": reported paths and result doc_path values start with "x/".
11. CLI: `sync --corpus <tmp folder> --state <tmp state>` with an injected fake embedder prints a line that matches `added 2 changed 0 removed 0 embedded \d+ reused 0 in [0-9.]+ s` for a folder with two files, exits 0, and a second run prints `added 0 changed 0 removed 0 embedded 0 reused \d+ in [0-9.]+ s`. Without --state it returns 2. Use the same way of running a command with an injected embedder as the existing tests in tests/test_cli.py.
12. Existing tests stay green; no test starts a server or calls a real model.

## Tests
One test per criterion, criteria 1 to 10 in tests/test_live_index.py and criterion 11 in tests/test_cli_sync.py. Because live.py is new, the tests fail before the change simply because the module does not exist; say so in the decision entry.