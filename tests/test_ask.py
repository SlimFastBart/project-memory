import io
import json

from docsearch.ask import (
    REFUSAL,
    ModelAnswer,
    ask,
    build_prompt,
    cited_numbers,
    parse_claude_output,
    split_refusal,
)
from docsearch.bm25 import Bm25Index, Result
from docsearch.chunking import Chunk
from docsearch.cli import main


def _chunk(i, text, headings=("Intro", "Types")):
    return Chunk(f"d{i}.md#0", f"d{i}.md", "T", headings, text)


def test_build_prompt_contains_everything():
    results = [Result(_chunk(1, "alpha text"), 1.0), Result(_chunk(2, "beta text"), 0.5)]
    p = build_prompt("What is it?", results)
    for s in ["[1]", "[2]", "d1.md", "d2.md", "Intro > Types", "alpha text", "beta text",
              "What is it?", REFUSAL, "NO_ANSWER:"]:
        assert s in p


def test_prompt_has_no_answer_rule_and_language_rule():
    p = build_prompt("Q?", [Result(_chunk(1, "alpha"), 1.0)])
    assert "NO_ANSWER:" in p
    assert "Answer in the language of the question" in p


def test_split_refusal_marker():
    assert split_refusal("NO_ANSWER: Nie wiem na podstawie dokumentacji.") == (
        True,
        "Nie wiem na podstawie dokumentacji.",
    )


def test_split_refusal_legacy_constant():
    assert split_refusal(REFUSAL) == (True, REFUSAL)


def test_split_refusal_normal_answer():
    assert split_refusal("Use a hint [1].") == (False, "Use a hint [1].")
    mid = "The NO_ANSWER: marker is documented [1]."
    assert split_refusal(mid) == (False, mid)


def test_ask_marked_refusal_sets_flag_and_strips_marker():
    index = Bm25Index([_chunk(1, "type hint annotations")])
    reply = ask("type hint", index, lambda p: ModelAnswer("NO_ANSWER: Nie wiem.", 0, 0))
    assert reply.refused is True and reply.answer == "Nie wiem."


LONG = " ".join(f"word{i:03d}" for i in range(70))[:500]  # 500 chars, spaces inside


def _results(*texts):
    return [Result(_chunk(i, t), 1.0) for i, t in enumerate(texts, 1)]


def test_max_chars_none_prompt_unchanged():
    results = _results("alpha text", LONG)
    expected = build_prompt("Q?", results)
    assert build_prompt("Q?", results, None) == expected
    assert LONG in expected and " ..." not in expected


def test_max_chars_cuts_at_whitespace_with_marker():
    p = build_prompt("Q?", _results(LONG), max_chars=100)
    body = p.split("\n")[3]
    assert body.endswith(" ...")
    text = body[: -len(" ...")]
    assert 0 < len(text) <= 100
    assert LONG.startswith(text)
    assert LONG[len(text)] == " "  # cut sits on a whitespace


def test_max_chars_short_fragment_unchanged():
    p = build_prompt("Q?", _results("short text"), max_chars=100)
    assert "\nshort text\n" in p and " ..." not in p


def test_max_chars_keeps_numbering_paths_headings():
    results = _results(LONG, LONG)
    full = build_prompt("Q?", results).split("\n")
    cut = build_prompt("Q?", results, max_chars=100).split("\n")
    header = lambda lines: [l for l in lines if l.startswith("[")]
    assert header(cut) == header(full) == ["[1] d1.md | Intro > Types", "[2] d2.md | Intro > Types"]


def test_ask_passes_max_chars_to_prompt():
    seen = []
    ask("word000", Bm25Index([_chunk(1, LONG)]), lambda p: seen.append(p) or ModelAnswer("x", 0, 0),
        max_chars=100)
    assert seen and " ..." in seen[0]


def test_cited_numbers():
    assert cited_numbers("A [2] and [1] and [2] and [9]", 3) == [2, 1]


def test_ask_returns_cited_source():
    index = Bm25Index([_chunk(1, "type hint annotations"), _chunk(2, "unrelated words")])
    reply = ask("type hint", index, lambda p: ModelAnswer("Use a type hint [1].", 0.02, 1.5))
    assert reply.answer == "Use a type hint [1]."
    assert [r.chunk.id for r in reply.sources] == ["d1.md#0"]
    assert (reply.cost_usd, reply.seconds) == (0.02, 1.5)


def test_ask_no_results_skips_runner():
    def boom(prompt):
        raise AssertionError("runner called")

    reply = ask("zzz", Bm25Index([_chunk(1, "alpha")]), boom)
    assert reply.answer == REFUSAL
    assert reply.sources == [] and reply.cost_usd == 0.0 and reply.seconds == 0.0


def test_parse_claude_output():
    out = json.dumps({"result": "hi", "total_cost_usd": 0.5, "duration_ms": 2500})
    assert parse_claude_output(out) == ModelAnswer("hi", 0.5, 2.5)
    assert parse_claude_output("{}") == ModelAnswer("", 0.0, 0.0)


def test_main_prints_answer_sources_cost(tmp_path):
    (tmp_path / "a.md").write_text("# Hints\n\nUse a type hint here.\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("# Other\n\nnothing\n", encoding="utf-8")
    buf = io.StringIO()
    code = main(["ask", "type hint", "--corpus", str(tmp_path)],
                runner=lambda p: ModelAnswer("Yes [1].", 0.01, 2.0), out=buf)
    text = buf.getvalue()
    assert code == 0
    assert "Yes [1]." in text
    assert "Sources:\n- a.md > Hints" in text
    assert "Cost: 0.0100 USD, 2.0 s" in text


def test_main_usage_errors():
    assert main([]) == 2
    assert main(["ask"]) == 2


def test_no_process_started(monkeypatch):
    import subprocess

    def fail(*a, **k):
        raise AssertionError("process started")

    monkeypatch.setattr(subprocess, "run", fail)
    assert main(["ask"]) == 2
    assert cited_numbers("[1]", 1) == [1]


def _captured_command(monkeypatch):
    import subprocess
    from types import SimpleNamespace

    from docsearch.ask import run_claude

    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"], seen["kwargs"] = cmd, kwargs
        return SimpleNamespace(returncode=0, stdout='{"result": "ok"}', stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    run_claude("the prompt")
    return seen


def test_run_claude_isolates_from_user_hooks(monkeypatch):
    cmd = _captured_command(monkeypatch)["cmd"]
    i = cmd.index("--setting-sources")
    assert cmd[i + 1] == "project"
    j = cmd.index("--settings")
    assert json.loads(cmd[j + 1]) == {"disableAllHooks": True}


def test_run_claude_keeps_base_command_and_stdin(monkeypatch):
    seen = _captured_command(monkeypatch)
    assert seen["cmd"][:4] == ["claude", "-p", "--output-format", "json"]
    assert seen["kwargs"]["input"] == "the prompt"


def test_every_claude_command_uses_isolation_args():
    import re
    from pathlib import Path

    import docsearch
    from docsearch.ask import CLAUDE_ISOLATION_ARGS

    assert "--setting-sources" in CLAUDE_ISOLATION_ARGS
    for path in Path(docsearch.__file__).parent.rglob("*.py"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if re.search(r"\[\s*[\"']claude[\"']\s*,", line):
                assert "CLAUDE_ISOLATION_ARGS" in line, f"{path.name}: {line}"
