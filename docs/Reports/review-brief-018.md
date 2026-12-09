# Review brief for task 018
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 3396603360f5935709195942192c4bf8c6cdb883 (git diff 3396603360f5935709195942192c4bf8c6cdb883...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-018.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| hard | scope | Dockerfile changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
## Diff stat
```
 Dockerfile                   |  2 +-
 README.md                    |  5 +--
 THIRD_PARTY_NOTICES.md       |  8 +++++
 corpus/corpora.json          |  3 +-
 docker-compose.upload.yml    |  2 +-
 docs/DECISIONS.md            |  8 +++++
 docs/Reports/018.md          | 34 +++++++++++++++++++
 docsearch/cli.py             |  2 +-
 docsearch/evalset.py         |  6 ++--
 tests/test_evalset.py        |  1 +
 tests/test_highway_corpus.py | 78 ++++++++++++++++++++++++++++++++++++++++++++
 tests/test_multi_corpus.py   |  2 +-
 12 files changed, 141 insertions(+), 10 deletions(-)
```

## Spec
```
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
```

## Report
```
Status: GREEN
Verdict: GREEN
Timing: build 100s, verify 15s

| N | criterion | test |
|---|-----------|------|
| 1 | CORPORA order, corpus_prefix values | test_1_corpora_and_prefix |
| 2 | highway question sets: 12/4/5, one file, pages 1..162 | test_2_question_sets |
| 3 | Real PDF: one document, "## Page 132", tread depth text in that section | test_3_real_pdf_loads_with_page_132 |
| 4 | BM25 returns page 132 in the top 5 | test_4_bm25_finds_page_132 |
| 5 | corpora.json: four keys in order, titles, three examples each | test_5_corpora_json |
| 6 | Dockerfile and docker-compose.upload.yml list highway | test_6_deploy_files_list_highway |
| 7 | Notices contain the licence strings; README has "Highway Code" and no highway number | test_7_notices_and_readme |
| 8 | Existing tests green, no network or model | full run: 358 passed (350 + 8 new); test_8_no_network_or_model_needed |

## Changed files
- docsearch/evalset.py (CORPORA, corpus_prefix)
- docsearch/cli.py (one line: the --corpora help text lists highway)
- corpus/corpora.json, Dockerfile, docker-compose.upload.yml
- THIRD_PARTY_NOTICES.md, README.md, docs/DECISIONS.md (entry 022)
- tests/test_highway_corpus.py (new)
- tests/test_evalset.py and tests/test_multi_corpus.py: the existing tests hard-coded the three corpora, so each got the highway entry (12/4/5 and the key set)

## Test result
`uv run --with pytest --with numpy python -m pytest -q`: 358 passed.

## Notes
- The PDF text breaks lines inside "tread depth \nof at least 1.6mm", so test 3 normalises whitespace before matching.
- Test 4 reads the page from the chunk headings.
- Tests 1 to 6 were not run against the old code, so "fails before" rests on reading: they check names, files and entries that did not exist.

## Left to do
- The owner runs the highway measurements; README numbers follow after that.
Stats: build 100s, verify 15s

```
