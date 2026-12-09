# Task 021: highlight only meaningful words, show the excerpt in search-only cards

Status: todo   Depends on: 020   Model: sonnet   Turns: 60

## Goal
The owner's check of task 020 in the browser showed two faults. (1) The highlight marks filler words ("the", "for", "a", "there") so the card is covered with yellow and the real answer words (tread, depth, 1.6mm) do not stand out. The excerpt choice has the same weakness: filler words count as matches. (2) In search-only mode the card shows the whole fragment (about 3000 characters) with highlights, not the excerpt. Fix both.

## Scope
- docsearch/excerpt.py: add STOPWORDS, a frozenset of common function words, English (a, an, the, of, to, in, on, at, for, from, by, with, and, or, but, is, are, was, were, be, been, do, does, did, i, you, he, she, it, we, they, my, your, what, which, who, whom, when, where, why, how, there, that, this, these, those, can, could, may, might, must, should, would, will, shall, not, no, if, as, than, then, so, such, any, all, some, more, most, up, out, into, about, over, under, after, before) and Polish (i, w, we, z, ze, na, do, od, po, za, o, u, że, ze, się, nie, jest, są, był, była, to, ten, ta, te, co, jak, kto, który, która, które, czy, lub, albo, oraz, ale, przez, dla, przy, pod, nad, bez, jeśli, jeżeli, gdy, który). The module exports a function query_terms(query: str) -> list[str] returning the distinct tokens of the query (docsearch.bm25.tokenize, do not change bm25.py) that are at least 3 characters long and whose unstemmed lowercase word is not in STOPWORDS (tokenise the raw words with the same regex \w+ first, test the stopword on the lowercase raw word, then stem). If every word of the query is a stopword, fall back to all words of at least 3 characters.
  - best_excerpt uses query_terms for scoring instead of the old token set; behaviour for everything else (sentence splitting, offsets, markers, max_chars) is unchanged.
- docsearch/api.py: add a key "terms" (list of strings: the stemmed terms from query_terms, so the page does not have to re-implement the stopword rule) to GET /search responses (top level, next to "query") and to POST /ask answers (top level). Existing keys unchanged.
- docsearch/static/index.html:
  - the highlight uses the server's "terms" when present: a word is marked when its lowercase form starts with a term (terms are already stems of at most 6 characters, so a word matches when word.startsWith(term) and word.length >= 3); when "terms" is missing fall back to the old behaviour but with a minimal client stopword check of the ten words the, for, and, are, was, with, you, not, that, this. No innerHTML, DOM methods only.
  - search-only cards show the excerpt (from "excerpt" with the "… " and " …" markers) highlighted, and under it a <details> element with the summary "Show the whole fragment" whose body holds the full fragment text highlighted the same way. When the key "excerpt" is missing the card shows the full text as before.
  - the numbers: path, "page N" and heading stay as they are.
- tests/test_excerpt.py (extend) and tests/test_page_excerpt.py (extend).
- docs/DECISIONS.md next entry (context: owner saw yellow on filler words and a wall of text; decision: stopword-aware terms computed on the server, excerpt in search-only cards, full fragment behind a details element; consequence: the stopword lists are small and hand written, a word list change changes highlights and excerpts but not retrieval).

## Do not touch
- docsearch/bm25.py, ask.py, judge, eval/, corpus/, README.md, docs/STATE.md, Dockerfile, compose files.

## Acceptance criteria
1. query_terms("What is the minimum tyre tread depth for a car?") returns the stems of minimum, tyre, tread, depth and car (in the order of the query) and none of what, is, the, for; query_terms("a the of") returns the fallback of words with at least 3 characters ("the") and query_terms("") returns [].
2. query_terms("Co musi zrobić kierujący przed zmianą pasa ruchu?") contains the stems of kierujący, zmianą, pasa, ruchu and not "co" or "przed" as stems of stopwords (przed is a stopword? it is NOT in the list above: it stays; check that "co" is gone).
3. On the real highway page 132 chunk the excerpt for "What is the minimum tyre tread depth for a car?" contains "1.6mm" and, when the old scoring was used, a sentence full of filler words would not win: assert that the chosen excerpt contains at least two of the words tread, depth, tyre.
4. GET /search and POST /ask return "terms" as a list of strings; unchanged keys stay.
5. The page source contains "Show the whole fragment", uses "terms" and "startsWith" for the highlight, still builds marks with createElement("mark") and has no innerHTML in the new code.
6. Existing tests stay green (367 plus new); no network, no model.

## Tests
One test per criterion. Tests of new behaviour fail before the change; say so in the decision entry.