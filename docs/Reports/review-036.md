Review: PASS

**What I checked.** I read the brief and the diff of `tests/test_readme_commands.py` and `docs/DECISIONS.md` (entry 042). I also compared them with the README lines that mention `docsearch`. I did not run the suite; the 473 passed / 1 skipped figure is the report's claim. Only the three expected files changed. `docsearch/`, `eval/`, `corpus/`, `docs/STATE.md`, existing tests and `README.md` are untouched.

**Criteria**
1. **Lists the commands and asserts a minimum.** The test prints the commands it found. It asserts at least 6, not the 8 the spec asks for. I confirmed the README yields exactly 6: lines 18, 19, 56, 174 and 175 in code blocks, plus the inline `claude mcp add` command on line 39. Line 24's inline span has nothing after `-m docsearch`, and the JSON `args` block is not matched. Reaching 8 would need README edits the spec forbids, so the shortfall comes from the spec, not the builder. The report flags it as NEEDS-EYES and decision 042 records it. The empty-match guard still works, so I treat this as an owner decision on the threshold, not a FAIL.
2. **Unknown flag is reported.** `test_unknown_flag_and_subcommand_are_reported` feeds a fake README with `--nonsense` and a bogus sub-command. It expects the exact problem strings from `check_commands`. This passes by construction; the file is new.
3. **Real README passes.** `test_readme_commands_are_accepted_by_the_cli` checks it. No README fix was needed, and decision 042 says so.
4. **Suite green, no network, no model.** The test only reads text. The reported result is 473 passed, 1 skipped.

**Code notes (not blocking)**
- The flag check looks for the flag anywhere in the function source or its `*_USAGE` constant, as the spec allows. It would accept a flag mentioned only in a comment, which is a weak spot.
- For `main` (the `ask` path), the test slices the source from `args[0] != "ask"` onward. If that string is renamed in `cli.py`, the test fails loudly with a `ValueError`, not silently.
- A third test, `test_valid_inline_command_passes`, is a small addition beyond the spec. It is harmless and covers the inline-span path.
- Decision 042 follows the context / decision / consequence format. It states the prose-flag limitation as the spec's Risks section requires.

**Open for the owner:** lower the minimum to 6 officially, or add README commands so 8 is reachable.
