# Task 005: the answer prompt must forbid answers made only of fragment numbers

Status: todo   Depends on: 004   Model: sonnet   Turns: 40

## Goal
With a local model (qwen2.5:7b through Ollama) and hybrid retrieval, 4 of 10 control questions got an answer made only of fragment numbers, for example "[2] [4]". The prompt rule says only "Mark each claim with the number of the fragment it comes from, like [2]", and the model reads it as "reply with the numbers". Tested by hand on the 4 failing questions and on one good one: replacing that rule line with the text below gives a real sentence with citations for all five (the context window is not the cause: the prompt is about 1000 tokens and a larger window changed nothing).

## Scope
- docsearch/ask.py, function build_prompt: replace the rule line "- Mark each claim with the number of the fragment it comes from, like [2]." with exactly this line: "- Write the answer as full sentences in your own words. After each sentence put the number of the fragment it comes from in square brackets, like [2]. Never reply with only numbers." Every other rule line, the order of the rules and the fragments part stay as they are. SYSTEM_PROMPT stays as it is.
- tests/ (the existing test file that checks build_prompt, find it with a search for build_prompt; plus a new test in tests/test_prompt_rules.py): update any assertion that names the old line; add the new tests below. Fake runners only.
- docs/DECISIONS.md: append the next entry (context: the observed failure and the manual check; decision: the new rule line; consequence: the Claude path gets the same prompt, so the Claude baseline numbers must be measured again, and the model run is a separate step, not part of this task). docs/STATE.md: update the last session line.

## Do not touch
- eval/questions/*.json (frozen), thresholds files, the retrievers, the judge, the refusal marker and its code, the Ollama runner, answers.py.

## Acceptance criteria
1. build_prompt contains the new rule line exactly and does not contain the old line.
2. The other rule lines (answer only from the fragments, the refusal rule with its marker, answer in the language of the question) are still present, in the same order, after the new line's position as before.
3. The prompt for a question with three fake fragments still lists the fragments as [1], [2], [3] with their path and headings, unchanged.
4. A fake runner that returns "Use the flag [1]." gives an answer that cited_numbers reads as [1] (the citation path still works).
5. Existing tests stay green; no test starts a server, opens a connection or calls a real model.

## Tests
One test per criterion in tests/test_prompt_rules.py; update the old assertions in the existing build_prompt test.