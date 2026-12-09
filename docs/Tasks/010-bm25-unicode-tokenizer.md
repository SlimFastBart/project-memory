# Task 010: BM25 tokenizer that reads non-English text

Status: todo   Depends on: 009   Model: sonnet   Turns: 60

## Goal
Phase 2 gate: Recall@5 on the Polish corpus ustawa (frozen threshold 0.90) is not met. Cause found by measuring: docsearch/bm25.py tokenizes with the pattern [a-z0-9_]+, so every Polish letter (a with ogonek, c with acute, e with ogonek, l with stroke, n with acute, o with acute, s with acute, z with acute, z with dot) cuts a word into fragments, and inflected forms never match. Make the BM25 tokenizer Unicode-aware and add light prefix stemming, so inflected forms of the same word share a token.

## Scope
- docsearch/bm25.py: the module pattern _TOKEN becomes r"\w+" (Unicode letters, digits, underscore). tokenize(text) lowercases, finds tokens with _TOKEN and then cuts every token longer than 6 characters to its first 6 characters (constant STEM_LENGTH = 6). Tokens of 6 characters or fewer stay unchanged. Bm25Index and everything else in the file keep their signatures; Bm25Index builds its term counts and queries through tokenize as before.
- tests/test_bm25_tokenize.py (new).
- docs/DECISIONS.md: append the next entry (context: ustawa Recall@5 below the frozen 0.90, ASCII-only tokenizer; decision: Unicode tokens and 6-character prefix stemming for all corpora; consequence: baselines must be re-measured, English corpora are expected to be unchanged or slightly better, the stem length was chosen after seeing the ustawa and English question sets, so it is a tuned value). docs/STATE.md: update the last session line.

## Do not touch
- eval/questions/*.json (frozen), eval/baseline/, eval/thresholds.json and the other threshold files, docsearch/chunking.py, docsearch/vectors.py, docsearch/hybrid.py, the prompt rules, the judge, the Ollama runner.

## Acceptance criteria
1. tokenize("Prędkość samochodu") returns ["prędko", "samoch"] (lowercase, Polish letters kept, cut to 6 characters).
2. tokenize("prędkości") and tokenize("prędkością") both return ["prędko"]: two inflected forms give the same token.
3. tokenize("km/h 50 api_v2") returns ["km", "h", "50", "api_v2"]: short tokens stay unchanged, digits and underscore are kept.
4. tokenize("") returns [].
5. A Bm25Index over two chunks, one with the text "Dopuszczalna prędkość pojazdu wynosi 50 km/h" and one with "Kierujący musi zachować ostrożność", ranks the first chunk first for the query "prędkością pojazdu" (the query uses another inflected form than the text).
6. A Bm25Index over English chunks still finds an exact word: a chunk with "install the package with pip" is first for the query "pip".
7. Existing tests stay green. Tests that fail only because they assert the old tokenization must be updated and each such change named in the decision entry; do not weaken any other test. No test starts a server, opens a connection or calls a real model.

## Tests
One test per criterion in tests/test_bm25_tokenize.py. The tests must fail before the change (criteria 1, 2 and 5 fail with the old tokenizer) and pass after it.