import json

import pytest

from docsearch.trace import TraceEntry, append_trace, read_trace


def _entry(chars=10, seconds=1.0):
    return TraceEntry("2026-01-01T00:00:00+00:00", chars, 2, False, False, 0.01, seconds)


def test_round_trip_one_json_object_per_line(tmp_path):
    path = tmp_path / "sub" / "trace.jsonl"
    entries = [_entry(10), _entry(20, 2.5)]
    for e in entries:
        append_trace(path, e)
    assert read_trace(path) == entries
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert all(isinstance(json.loads(line), dict) for line in lines)
    assert set(json.loads(lines[0])) == {
        "timestamp", "question_chars", "sources", "refused", "error", "cost_usd", "seconds", "model"
    }


def test_malformed_line_names_line_number(tmp_path):
    path = tmp_path / "t.jsonl"
    append_trace(path, _entry())
    with path.open("a", encoding="utf-8") as f:
        f.write("\nnot json\n")
    with pytest.raises(ValueError, match="line 3"):
        read_trace(path)
