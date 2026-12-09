# Task 031: docs/ARCHITECTURE.md, the map for a team that takes the project over

Status: todo   Depends on: 030   Model: sonnet   Turns: 60

## Goal
The owner wants project-memory to be a good starting point that a small team can take and extend. A newcomer needs one page that says what the modules are, how one question flows through them, where to plug in something else, and what is deliberately missing. Documentation only; no behaviour change.

## Scope
- New file docs/ARCHITECTURE.md, English, short sentences, at most about 250 lines. Every statement must come from the code in docsearch/ or from docs/DECISIONS.md. Do not invent behaviour; if unsure, read the module.
- Sections, in this order:
  1. What it is (3 sentences).
  2. Module map: a table with one row for EVERY .py file in docsearch/ (name, one-line job). Order by the path of one question: corpus, chunking, bm25, vectors, hybrid, retrieval, ask/answers/promtext, refusal, render, api, mcp_server, cli, then the evaluation modules (evalset, metrics, judge, report, gate, trace, tracking), then the rest.
  3. Flow of one question: numbered list from the HTTP/CLI call to the cited answer, naming the functions it passes through.
  4. Extension points: how to add (a) another model backend, (b) another retriever, (c) another file type besides .md and .pdf, (d) another corpus. For each: the file and function to change, the interface it must keep, and the test that guards it. Reference real names only.
  5. Evaluation: what a frozen set is, which command measures Recall@5, MRR, faithfulness, citation accuracy and refusal rate, and that thresholds are frozen by decision 009.
  6. What is not here: no login or users (every uploaded file is visible to everyone), no persistent deployment recipe, no queue for long uploads, the fixed limits already listed in README. One line each on how a team would add it.
- tests/test_architecture_doc.py (new): asserts that docs/ARCHITECTURE.md exists and that every docsearch/*.py file except __init__.py and __main__.py is mentioned by name in it. Fails before the doc exists.
- docs/DECISIONS.md next entry (context: handover goal; decision: one architecture page guarded by a test that every module is named; consequence: adding a module requires adding it to the page).

## Do not touch
- docsearch/*.py, eval/, corpus/, README.md, docs/STATE.md, Dockerfile, existing tests.

## Acceptance criteria
1. docs/ARCHITECTURE.md exists with the six sections above, in that order.
2. Every docsearch/*.py module (except __init__ and __main__) is named in the module table.
3. Every function or file named in the extension points exists in the code (the test greps a few of them, at least five distinct names).
4. The new test fails without the doc and passes with it; the whole suite stays green; no network, no model.

## Tests
As listed.