# Task 033: prove the extension points in docs/ARCHITECTURE.md with tests

Status: todo   Depends on: 032   Model: sonnet   Turns: 60

## Goal
Section 4 of docs/ARCHITECTURE.md tells a team how to add another model backend, another retriever, another file type and another corpus. Task 031 wrote it from the code but never exercised it (its report says so). A map that was never walked is a risk for a handover. Walk each route once, in tests, with the smallest real implementation.

## Scope
- tests/test_extension_points.py (new). For EACH extension point named in section 4 of docs/ARCHITECTURE.md, one test class or test that does exactly what the page says, with a tiny real implementation written inside the test file (no model, no network, no new dependency):
  a. another model backend: a Runner (callable prompt -> ModelAnswer) used through ask() and through create_app (runner_factory or the injected runner), answer and sources come back as the page says;
  b. another retriever: a small class with only search(query, limit) -> list[Result], used through ask() and through create_app(index=...), and also wrapped by HybridIndex or RerankedIndex if the page says it can be;
  c. another corpus: a second entry in create_app(corpora=...), selected with the corpus field of /ask and /search, unknown corpus gives 400;
  d. another file type: follow the page literally in the test (for example through the function it names). If the page's route cannot work without changing code under docsearch/, do NOT change the code: correct the page in section 4 so it says what is true, and say so in the decision entry.
- If any statement in section 4 turns out to be false, fix the sentence in docs/ARCHITECTURE.md (minimal edit), keep tests/test_architecture_doc.py green.
- docs/DECISIONS.md next entry (context: handover goal and the unexercised map; decision: one test per extension point; consequence: a change that breaks an extension route fails a test, and the list of corrections made to the page, if any).

## Do not touch
- docsearch/*.py, eval/, corpus/, README.md, docs/STATE.md, existing tests.

## Acceptance criteria
1. One test per extension point a, b, c, d exists and passes.
2. Each test uses only code that already exists in docsearch/; no production file changes.
3. Every correction made to docs/ARCHITECTURE.md is listed in the decision entry (or the entry says none were needed).
4. Whole suite green; no network, no model. Say in the report which of the new tests would fail if the named function changed its interface (reasoned from the code, not run).

## Tests
As listed.