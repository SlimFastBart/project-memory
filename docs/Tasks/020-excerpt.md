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