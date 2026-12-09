import socket
import subprocess

from docsearch.ask import NO_ANSWER, REFUSAL, ModelAnswer, ask, build_prompt, cited_numbers, split_refusal
from docsearch.bm25 import Bm25Index, Result
from docsearch.chunking import Chunk

OLD_LINE_START = "- Write the answer as full sentences"
NEW_LINE = (
    "- When the fragments do contain the answer, write the answer as full sentences in your own "
    "words. After each sentence put the number of the fragment it comes from in square brackets, "
    "like [2]. Never reply with only numbers."
)


def _chunk(i):
    return Chunk(f"d{i}.md#0", f"d{i}.md", "T", ("Intro", f"Part {i}"), f"flag text {i}")


def _prompt():
    return build_prompt("Which flag?", [Result(_chunk(i), 1.0) for i in (1, 2, 3)])


def test_new_rule_line_replaces_old_one():
    lines = _prompt().split("\n")
    assert NEW_LINE in lines
    assert not any(line.startswith(OLD_LINE_START) for line in lines)


def test_other_rules_keep_their_order():
    lines = _prompt().split("\n")
    assert lines[lines.index("Rules:") + 1:] == [
        "- Answer only from the fragments above.",
        NEW_LINE,
        f"- If the fragments do not contain the answer, reply with {NO_ANSWER} followed by the sentence "
        f'"{REFUSAL}" written in the language of the question, and nothing else.',
        "- Answer in the language of the question.",
    ]


def test_fragments_part_unchanged():
    assert _prompt().startswith(
        "Documentation fragments:\n\n"
        "[1] d1.md | Intro > Part 1\nflag text 1\n\n"
        "[2] d2.md | Intro > Part 2\nflag text 2\n\n"
        "[3] d3.md | Intro > Part 3\nflag text 3\n\n"
        "Question: Which flag?\n"
    )


def test_cited_answer_from_fake_runner_is_read():
    reply = ask("flag", Bm25Index([_chunk(1)]), lambda p: ModelAnswer("Use the flag [1].", 0, 0))
    assert cited_numbers(reply.answer, 1) == [1]
    assert [r.chunk.id for r in reply.sources] == ["d1.md#0"]


def test_refusal_from_fake_runner_is_recognised():
    text = f"{NO_ANSWER} {REFUSAL}"
    reply = ask("flag", Bm25Index([_chunk(1)]), lambda p: ModelAnswer(text, 0, 0))
    assert split_refusal(text) == (True, REFUSAL)
    assert reply.refused and reply.answer == REFUSAL and reply.sources == []


def test_prompt_path_opens_no_process_or_connection(monkeypatch):
    def fail(*a, **k):
        raise AssertionError("process or connection started")

    monkeypatch.setattr(subprocess, "Popen", fail)
    monkeypatch.setattr(socket.socket, "connect", fail)
    reply = ask("flag", Bm25Index([_chunk(1)]), lambda p: ModelAnswer("Use the flag [1].", 0, 0))
    assert reply.answer == "Use the flag [1]."
