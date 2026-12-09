Review: PASS

Task 016 meets all four acceptance criteria. I read the diff and the page script. I did not run the tests, and the report doesn't either. The scripted audit found nothing.

**Criteria**
1. **Wording.** The tagline "Search in " is only used when `noModel` is true. The button text "Search" is set in the search-only branch of the `/backends` handler. "Ask", "answered with sources" and "No model found." are all still in the page source. `test_search_wording_guarded_and_model_wording_kept` checks this.
2. **Hiding.** The search-only branch sets `modelNote.hidden = true` and `modelSelect.hidden = true`. It never sets `modelNote.hidden = false`. `test_search_only_hides_select_and_note` checks this.
3. **Placeholder.** "Search the documentation" is set in the search-only branch. The model placeholder "Ask about the documentation" is kept. `test_search_only_placeholder` checks both.
4. **Existing tests.** The report says 337 passed (333 existing plus 4 new). The new tests only read the page source, so they use no browser, server or model.

**Other checks**
- **Tagline order.** `/corpora` and `/backends` load independently, but the tagline comes out right in either order. If `/backends` finishes first, the tagline is "Search in the documentation". When `/corpora` finishes, `applyCorpus` reads `noModel` and sets "Search in <title>". Changing the corpus also uses `noModel`.
- **Fallback note.** "No answer model is available here, showing the matching fragments." is kept, and `test_fallback_note_kept` covers it.
- **Model mode.** The page is unchanged. If `/backends` itself fails, the model note still shows, which matches the `.catch` branch and the report's note.
- **Scope.** The diff touches only the page, the new test file, the decision entry and the report. The decision entry (019) records context, decision and consequence.

**Minor points, not reasons to fail**
- The report says the new tests were not run against the old page. The decision entry says they fail before the change, and that follows from the old source: it had no "Search in " and showed the note.
- `test_search_wording_guarded_and_model_wording_kept` checks the "Search in " guard by looking for `noModel` in the 60 characters before it. That is brittle but works today.
- The decision entry is numbered 019, following the existing entries in `docs/DECISIONS.md`.

**Open for the owner:** check the look in a browser (search-only mode and model mode).
