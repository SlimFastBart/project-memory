Review: PASS

I checked the diff against the spec and read the new tests. I did not run the suite, so the 470 passed, 1 skipped result is the builder's report and is unconfirmed by me.

**Criteria**
1. `live.py` adds `not force and` to the shortcut condition. With `force=True` the file is read and hashed. `test_force_finds_change_with_same_size_and_mtime` restores the mtime with `os.utime`. It checks that plain `sync()` reports nothing and that `sync(force=True)` reports `a.md` changed and embeds the new text. Met.
2. `test_force_on_unchanged_folder_embeds_nothing` checks that nothing changes and 0 texts are embedded. The content hash still decides. Met.
3. `_call_refresh` returns isError "force must be true or false" for non-boolean values. It calls `refresh(force=True)` only when force is true, and `refresh()` otherwise. The test records the kwargs of each call: `[{"force": True}, {}, {}]`. The "yes" case is covered. Met.
4. The schema has an optional boolean `force` property with no `required` key, and `test_tools_list_shows_force_property` checks it. Met.
5. `cli.sync` parses `--force` and passes it to `LiveIndex.sync`. The `mcp --live` `refresh(force=False)` passes it on too. Two spy tests cover both paths, and the usage string is updated. Met.
6. The report claims a green suite with the fake embedder only, and the diff shows no network or model use. I could not confirm the run.

**Audit finding (hard, scope): `tests/test_mcp_live.py`**
- The change is one line. The old assertion was `inputSchema == {"type": "object", "properties": {}}`, which the spec's own schema change makes false.
- The "Do not touch" rule allows existing tests "except one-line additions". This is a one-line replacement rather than an addition. It was unavoidable, and it is disclosed in the report and in decision 041.
- The new assertion, `list(properties) == ["force"]`, still checks the schema.
- I treat this as acceptable and not a FAIL reason. The owner may want to glance at it.

**Other checks**
- Nothing was touched in eval/, corpus/, README, STATE.md, `bm25.py`, `chunking.py` or `api.py`.
- Entry 041 in `docs/DECISIONS.md` follows 040 and has context, decision and consequence.
- Default behaviour is unchanged, and the cli change is minimal.

**Minor notes (not blocking)**
- "Fails before the change" was not run against the old code. Every new test uses the new `force` parameter or schema, so each fails without the change by construction. The builder disclosed this.
- `handle_message` passes `params.get("arguments", {})`. If a client sends `"arguments": null`, `_call_refresh` falls back to force=False through its `isinstance` check, so it does not crash.
