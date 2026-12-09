# Review brief for task 020
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 1379c7eeaec14099f869ff79494fd30713a5ef1a (git diff 1379c7eeaec14099f869ff79494fd30713a5ef1a...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-020.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| hard | scope | tests/test_api.py changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
| hard | scope | tests/test_multi_corpus.py changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
## Diff stat
```
 docs/DECISIONS.md           |  8 ++++++
 docs/Reports/020.md         | 20 +++++++++++++
 docsearch/api.py            |  8 ++++++
 docsearch/excerpt.py        | 68 +++++++++++++++++++++++++++++++++++++++++++
 docsearch/static/index.html | 38 ++++++++++++++++++++++--
 tests/test_api.py           |  2 +-
 tests/test_excerpt.py       | 70 +++++++++++++++++++++++++++++++++++++++++++++
 tests/test_multi_corpus.py  |  2 +-
 tests/test_page_excerpt.py  | 14 +++++++++
 9 files changed, 225 insertions(+), 5 deletions(-)
```

## Spec
```
# Task 020: source preview shows the matching sentence, highlighted

Status: todo   Depends on: 019   Model: sonnet   Turns: 70

## Goal
Owner tested the Highway Code: the answer about tyre tread depth is right and cites source [1] (page 132), but the source preview under "Sources" shows the first words of the fragment ("Window tints. You MUST NOT use a vehicle with excessively dark tinting ...") and not the tread depth sentence. It looks as if the source were wrong. The preview must show the part of the fragment that is closest to the question, and the matching words must be highlighted. This is the same for sources of /ask and the cards of the search-only mode.

## Scope
- Find where the preview of a source is cut (the "Sources" cards and the fragment cards in docsearch/static/index.html, and the server side that builds the "text" or "snippet" of each source in docsearch/api.py; use grep for the shortening and for "..." handling). Keep the full fragment text in the response as it is today (do not shorten what the API returns beyond what it already does); add a new key "excerpt" to each source of POST /ask and each result of GET /search: a string of at most 280 characters taken from the fragment text, plus "excerpt_start" (integer offset of the excerpt in the text; 0 when it starts at the beginning).
- New module docsearch/excerpt.py with a pure function best_excerpt(text: str, query: str, max_chars: int = 280) -> tuple[str, int]:
  - split the text into sentences with a simple rule (split after ". ", "? ", "! ", ".\n" and at blank lines; keep a sentence together with its terminator; do not split after a digit followed by a dot at the start of a numbered item such as "3. ", and do not split inside "e.g." or "i.e."; sentences longer than max_chars are cut at whitespace);
  - tokenise the query and each sentence with docsearch.bm25.tokenize (same stemming as retrieval; do NOT change bm25.py); drop tokens shorter than 3 characters;
  - score each sentence by the number of distinct query tokens it contains, ties broken by the earlier sentence; take the best sentence, and extend it with the following sentences while the total stays within max_chars; if the best score is 0 return the text from the start cut to max_chars at whitespace;
  - when the excerpt does not start at the beginning of the text prefix it with "… " and when it does not end at the end of the text suffix it with " …" (these markers do not count in the offset; offset is the start index in the original text). Return (excerpt, offset).
- docsearch/api.py: use best_excerpt(chunk.text, question_or_query) to fill "excerpt" and "excerpt_start" in /ask sources and /search results. For /ask the question text is the query. Do not touch the answer or the prompt.
- docsearch/static/index.html: show the excerpt when present (fall back to the old preview when the key is missing); wrap each word of the excerpt whose lowercase form begins with the first 3 or more characters of a query token (use the same minimum of 3 characters and a stem prefix of 5) in a <mark> element, built with DOM methods (createElement, textContent), never with innerHTML; style mark with the existing --hl colour variable for background and keep text colour readable in the dark and light themes. The search-only cards keep showing the full fragment text as they do today but with the same <mark> highlighting of the query words.
- tests/test_excerpt.py (new, pure function and API), tests/test_page_excerpt.py (new, string assertions on the page source).
- docs/DECISIONS.md next entry (context: preview looked like a wrong source although the citation was right; decision: excerpt chosen by query-token overlap with the retrieval tokenizer, added as new keys, full text unchanged; consequence: the excerpt is a display aid only, the model sees the same prompt as before; the page was checked by string assertions).

## Do not touch
- docsearch/bm25.py, ask.py prompt rules, judge, eval/, corpus/, README.md, docs/STATE.md, Dockerfile, compose files.

## Acceptance criteria
1. best_excerpt on a text with three sentences where only the second contains the query words returns that sentence (plus following sentences within the limit), offset > 0, prefix "… ".
2. Query "minimum tyre tread depth for a car" on the real page 132 text of corpus/highway (load it with the existing loader and take the chunk that contains "tread depth of at least 1.6mm") returns an excerpt containing "1.6mm" and not starting with "Window tints".
3. A text with no query overlap returns the beginning of the text, offset 0, no leading marker; a text shorter than max_chars is returned whole without markers; the result is never longer than max_chars plus the two markers.
4. Numbered items like "3. Przepisu ust. 2 nie stosuje się ..." are not split after "3." and a Polish query finds the sentence (ustawa text page 26 from corpus/ustawa: query "zmiana pasa ruchu" returns an excerpt containing "pasa ruchu").
5. POST /ask sources and GET /search results contain "excerpt" and "excerpt_start"; "text" is unchanged; for a fake chunk the excerpt is the matching sentence.
6. The page source builds highlights with createElement("mark") and does not assign innerHTML anywhere in the new code (assert that the string "innerHTML" does not occur in index.html at all if it did not before; otherwise that the new function does not use it), contains "excerpt" and the min length 3 rule.
7. Existing tests stay green (358 plus new... use the real count); no network, no model.

## Tests
One test per criterion. Tests of new behaviour fail before the change; say so in the decision entry.
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 182s, verify 21s

| N | criterion | test |
|---|-----------|------|
| 1 | best_excerpt returns the matching middle sentence, offset > 0, prefix "… " | tests/test_excerpt.py::test_1_matching_middle_sentence |
| 2 | Highway page 132 chunk: excerpt contains "1.6mm", not "Window tints" | tests/test_excerpt.py::test_2_highway_tread_depth |
| 3 | No overlap gives start of text, short text whole, length bound | tests/test_excerpt.py::test_3_no_overlap_short_and_limit |
| 4 | Numbered items not split; Polish query finds "pasa ruchu" on ustawa page 26 | tests/test_excerpt.py::test_4_numbered_items_polish |
| 5 | /ask sources and /search results carry excerpt and excerpt_start, text unchanged | tests/test_excerpt.py::test_5_api_keys |
| 6 | Page uses createElement("mark"), no innerHTML in index.html, excerpt, min length 3 | tests/test_page_excerpt.py::test_6_page_highlights_without_innerhtml |
| 7 | Existing tests green, no network or model | full run: 367 passed (361 before + 6 new) |

Changed files: docsearch/excerpt.py (new), docsearch/api.py, docsearch/static/index.html, docs/DECISIONS.md (entry 024), tests/test_excerpt.py (new), tests/test_page_excerpt.py (new). Two existing tests that assert exact key sets were extended by the new keys: tests/test_api.py, tests/test_multi_corpus.py.

Test result: `uv run --with pytest --with numpy python -m pytest -q` gives 367 passed.

Left to do: the page was checked by string assertions only, not in a browser (the highlight rendering and dark/light colours deserve a look). I did not run the new tests against the old code to confirm they fail first; they test a module and keys that did not exist, so they could not have passed.
Stats: build 182s, verify 21s

```
