# Task 001: green test suite in the new repository

Status: todo   Depends on: none   Model: sonnet   Turns: 40

## Goal
The repository started from the code of docsearch. Ten tests still refer to files that exist only in docsearch (its README, its eval result files, its docs). The suite must be green again before new work starts, without weakening what the tests protect. Run the suite first and read each failure.

## Scope
Failing tests today:
- tests/test_readme.py (five tests about the docsearch README and its numbers): delete the file; the README is a stub now
- tests/test_compose.py::test_no_real_password_in_tracked_files and tests/test_dockerfile.py::test_docker_doc_has_both_variants: read what file they need; if the file is docsearch-only documentation, adapt the test to the files that exist (docker-compose.yml, .env.example, Dockerfile) and keep the check on real passwords
- tests/test_evalset.py::test_real_eval_set_matches_real_corpus and tests/test_injection.py::test_real_corpus_and_cases_load: the question sets now live in eval/questions/ (fastapi-questions.json, docker-questions.json, ustawa-questions.json, and the holdout and unanswerable files) and the corpora in corpus/fastapi, corpus/docker, corpus/ustawa. Adapt the tests so that every question's source file exists in its corpus (for the PDF, the file exists), every file name is a string, and the question ids are unique inside each file. If the injection test needs cases that exist only in docsearch, say so in the decision entry and skip nothing silently: remove the test only if its fixture is truly absent
- tests/test_report.py::test_real_eval_folder_loads: it counts docsearch result files that are not in this repository; make it not depend on the real eval folder (use a temporary folder)
- docs/DECISIONS.md: append entry 003 saying which tests were removed or adapted and why

## Do not touch
- eval/questions/*.json (frozen), corpus/, the code in docsearch/ except where a test needs a one line fix, LICENSE

## Acceptance criteria
1. The full suite passes: no failure, no skipped test that used to run.
2. The question files are read by one test that checks the rules above (existing sources, unique ids, valid JSON).
3. No test starts a server, opens a connection, downloads a model or calls a real model.
4. tests/test_readme.py is gone and nothing else refers to the docsearch README.

## Tests
One test per criterion where a new test is needed.