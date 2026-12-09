# Task 018: register the English Highway Code corpus "highway"

Status: todo   Depends on: 017   Model: sonnet   Turns: 60

## Goal
The repository now contains corpus/highway/highway-code-northern-ireland-2020.pdf (The Official Highway Code for Northern Ireland, 2020, Crown copyright, Open Government Licence v3.0) and the frozen question files eval/questions/highway-questions.json (12), highway-holdout.json (4) and highway-unanswerable.json (5). They name the document as "highway/highway-code-northern-ireland-2020.pdf" and give PDF page numbers, exactly like the ustawa files. This task makes "highway" a corpus everywhere "ustawa" is one, and adds it to the demo. Measurements are run by the owner afterwards; this task does not run them.

## Scope
- docsearch/evalset.py: CORPORA becomes ("fastapi", "docker", "ustawa", "highway"); corpus_prefix returns "<name>/" for "ustawa" and "highway" and "" otherwise (update its docstring). Check every other place that special-cases "ustawa" (grep for the string in docsearch/ and tests/) and make it cover "highway" as well where the behaviour is about PDF corpora (document path prefix, page-aware metrics, serve/eval/sync/mcp --corpus NAME). Do not change behaviour for the other corpora.
- corpus/corpora.json: add "highway" with title "The Highway Code (Northern Ireland edition, 2020)" and exactly three examples: "What is the minimum tyre tread depth for a car?", "Who has priority when I reach a roundabout?", "What should I do if my car breaks down on a motorway?". Keep the other three entries unchanged. The order of keys: fastapi, docker, ustawa, highway.
- Dockerfile: the CMD corpora list becomes fastapi,docker,ustawa,highway. docker-compose.upload.yml: the same list in its command. Nothing else in these two files.
- THIRD_PARTY_NOTICES.md: add a section for corpus/highway: title The Official Highway Code for Northern Ireland, twentieth impression 2020, prepared by the Department for Infrastructure (Northern Ireland), Crown copyright 2015, licensed under the Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/); source: https://www.nidirect.gov.uk/sites/default/files/publications/the-official-Highway-Code-for-Northern-Ireland-2020.PDF; changes: none to the PDF, text extracted per page at indexing time; remark that the licence requires acknowledging the material as Crown copyright and naming the source document, and that this edition is not the Great Britain edition (rules differ in places, for example the breath alcohol limit of 35 microgrammes per 100 millilitres) and is not legal advice.
- README.md: in "Quick start" and wherever the three demo corpora are listed, say four (FastAPI docs, Docker docs, a Polish traffic act, the Highway Code for Northern Ireland). Do NOT add measured numbers for highway (they do not exist yet). In "Limits, honestly" add one sentence: the Highway Code corpus was added later and its measurements are not in this README yet. Keep every other sentence.
- tests/test_highway_corpus.py (new).
- docs/DECISIONS.md: next entry (context: English demo corpus for non-Polish readers; decision: highway added as a PDF corpus with the path prefix highway/, questions frozen before any measurement; consequence: thresholds apply unchanged, nothing was tuned on these questions, README numbers follow after the owner's run).

## Do not touch
- eval/questions/*.json (all, including the highway files), eval/baseline/, threshold files, corpus/ files other than corpora.json, LICENSE, docs/STATE.md, docsearch files not named above except where the grep in the first bullet requires a one-line change.

## Acceptance criteria
1. evalset.CORPORA has the four names in that order; corpus_prefix("highway") == "highway/", corpus_prefix("ustawa") == "ustawa/", corpus_prefix("docker") == "" and corpus_prefix(None) == "".
2. load_corpus_set("highway") returns 12 main, 4 holdout and 5 unanswerable questions; every main and holdout question has exactly one file "highway/highway-code-northern-ireland-2020.pdf" and at least one page; page numbers are integers between 1 and 162.
3. Loading corpus/highway with prefix "highway/" gives exactly one Document whose path is "highway/highway-code-northern-ireland-2020.pdf" and whose text contains "## Page 132" and the text "tread depth of at least 1.6mm" in the section of page 132 (use the existing loader; this test reads the real PDF in the repository and needs no network or model).
4. BM25 search over the real corpus/highway (chunk it with the existing chunking, build the BM25 index) for "minimum tyre tread depth for a car" returns a chunk from page 132 among the top 5 (a sanity check of the page numbering, not a quality threshold).
5. corpus/corpora.json: valid JSON, four keys in the stated order, each with a non-empty title and exactly three examples; every key is in CORPORA.
6. Dockerfile CMD and docker-compose.upload.yml contain "fastapi,docker,ustawa,highway".
7. THIRD_PARTY_NOTICES.md contains "Open Government Licence", "Crown copyright" and "nidirect.gov.uk"; README.md contains "Highway Code" and does not contain the string "highway" next to a decimal number.
8. Existing tests stay green (350 plus new); no network, no model.

## Tests
One test per criterion in tests/test_highway_corpus.py. Tests of new behaviour fail before the change; say so in the decision entry.