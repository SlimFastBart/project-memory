# Task 007: freeze the gate thresholds in the repo

Status: todo   Depends on: 006   Model: sonnet   Turns: 40

## Goal
Phase 1 ends when the thresholds are frozen. They were proposed after measuring the baseline on FastAPI and Docker (hybrid retrieval, judge Claude Haiku). The measured numbers: Recall@5 0.95 (FastAPI main) and 0.917 (Docker main); Claude answers faithfulness 0.99, citation accuracy 0.96 to 1.0, refusal 1.0; local qwen2.5:7b faithfulness 0.93 to 0.99, citation accuracy 0.74 to 0.92, refusal 0.92 to 1.0. This task writes the owner-approved thresholds into three files and tests that they stay as they are, so a change needs a decision entry.

## Scope
- eval/thresholds.json (new): {"recall_at_5": 0.90, "mrr": 0.0}. MRR is reported but not gated, so its limit is 0.0.
- eval/answer_thresholds.json (new): the Claude profile, {"faithfulness": 0.95, "citation_accuracy": 0.90, "refusal_rate": 0.90}.
- eval/answer_thresholds_local.json (new): the local-model profile, {"faithfulness": 0.90, "citation_accuracy": 0.0, "refusal_rate": 0.0}. Citation accuracy and refusal rate of a local model are reported but not gated, so their limits are 0.0. It is used with the existing flag: eval-answers --gate --thresholds eval/answer_thresholds_local.json.
- tests/test_frozen_thresholds.py (new): see Tests. It reads the three files from the repo root (use Path(__file__).resolve().parents[1] / "eval").
- docs/DECISIONS.md: append the next entry (context: phase 1 gate; decision: the three files above with these numbers, Claude profile as the default, local profile selected with --thresholds, MRR and the local model's citation accuracy and refusal rate are reported not gated; consequence: changing a number needs a new decision entry and a changed test). docs/STATE.md: update the last session line.
- docs/ROADMAP.md is not edited (the planning document lives in Claude Docs).

## Do not touch
- docsearch/gate.py, docsearch/cli.py and every other file under docsearch/ (the gate code already reads these files), eval/questions/*.json (frozen), eval/baseline/.

## Acceptance criteria
1. eval/thresholds.json loads with load_thresholds to Thresholds(0.90, 0.0).
2. eval/answer_thresholds.json loads with load_answer_thresholds to AnswerThresholds(0.95, 0.90, 0.90).
3. eval/answer_thresholds_local.json loads with load_answer_thresholds to AnswerThresholds(0.90, 0.0, 0.0).
4. With the Claude profile, check_answer_gate returns no failures for an AnswerReport with faithfulness 0.987, citation accuracy 0.979, refusal rate 1.0, and returns a failure for each of: faithfulness 0.94, citation accuracy 0.89, refusal rate 0.89 (use the AnswerReport constructor the existing tests in tests/test_gate.py use).
5. With the local profile, check_answer_gate returns no failures for faithfulness 0.93, citation accuracy 0.74, refusal rate 0.75, and one failure for faithfulness 0.89.
6. With eval/thresholds.json, check_gate returns no failures for Recall@5 0.917 with MRR 0.0 and one failure for Recall@5 0.89 (use the RetrievalReport constructor from tests/test_gate.py).
7. Existing tests stay green; no test starts a server, opens a connection or calls a real model.

## Tests
One test per criterion in tests/test_frozen_thresholds.py. Each of criteria 1 to 3 asserts the exact numbers, so editing a threshold file makes a test fail.