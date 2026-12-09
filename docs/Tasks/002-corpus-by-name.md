# Task 002: question sets and evaluation by corpus name

Status: todo   Depends on: 001   Model: sonnet   Turns: 50

## Goal
The repository holds three corpora (corpus/fastapi, corpus/docker, corpus/ustawa) and nine frozen question files in eval/questions: for each corpus NAME-questions.json (main), NAME-holdout.json (control) and NAME-unanswerable.json (no answer in the corpus). The evaluation code still expects the old layout (questions.json, holdout.json, unanswerable.json). The owner wants to run any evaluation for one corpus by name. Task 001 is merged.

## Scope
- docsearch/evalset.py: load_questions must accept questions without a iles key (the unanswerable files have none) and with an optional pages list (the ustawa questions have it); a new function loads the three sets of one corpus by name from eval/questions; unknown corpus name gives a clear one line error
- docsearch/cli.py: the evaluation commands that read question sets and a corpus (eval-retrieval, eval-answers, and the other ones that load the eval set) accept --corpus NAME (default astapi); the corpus folder is corpus/NAME and the question files come from eval/questions; result files get the corpus name in their file name when it is not astapi
- delete corpus/docker/compose/release-notes.md: decision 002 says the Docker corpus has no release notes
- tests: temporary folders and fake retrievers only; one test per criterion
- docs/DECISIONS.md: append entry 004; docs/STATE.md: update the last session line

## Do not touch
- eval/questions/*.json (frozen), the metrics code, the judge, the retrievers, the PDF handling (a later task adds PDF reading; for the ustawa corpus the file list is simply not loaded yet and the command says so in one line)

## Acceptance criteria
1. Loading a question file without iles works; a question with pages keeps them.
2. Loading corpus docker returns its main, holdout and unanswerable questions; an unknown name raises one clear error.
3. eval-retrieval --corpus docker uses corpus/docker and the docker question files (test with a tiny temporary corpus and the real file names resolved through a parameter).
4. Without --corpus the behaviour for fastapi is unchanged (existing tests stay green).
5. For --corpus ustawa the commands print one line saying PDF reading is not available yet and return a non-zero code.
6. corpus/docker/compose/release-notes.md is gone and no test or document refers to it.
7. No test starts a server, opens a connection, downloads a model or calls a real model.

## Tests
One test per criterion.