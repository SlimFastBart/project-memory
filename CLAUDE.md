# project-memory: working rules

project-memory (working name) indexes documents (Markdown and PDF) and answers questions about them with citations. It started from the code of docsearch and will be published as a public repository. Planning lives in Claude Docs (ids in docs/STATE.md).

- Read docs/STATE.md first, then docs/DECISIONS.md.
- Every decision that changes behaviour, structure or a default goes into docs/DECISIONS.md (context, decision, consequence).
- Behaviour changes need a test that fails before the change and passes after it.
- Never call the Anthropic API. The model is reached only through the claude command line tool or a local Ollama model.
- Tests never call a real model; they use fake runners.
- The question sets in eval/questions are frozen: do not edit them. A change needs a decision entry and the owner's word.
- The repository must contain no private documents of the owner: only code and the demo corpora in corpus/ (each with its licence file).
- Commit messages: short imperative subject, the reason in the body when it is not obvious.