import io
import json

from docsearch.cli import main
from docsearch.live import SyncReport
from docsearch.mcp_server import handle_message, serve


class FakeIndex:
    def search(self, query, limit):
        return []


class FakeEmbedder:
    def __call__(self, texts):
        rows = []
        for text in texts:
            row = [float(text.lower().count(c)) for c in "abcdefghijklmnopqrstuvwxyz"]
            norm = sum(x * x for x in row) ** 0.5 or 1.0
            rows.append([x / norm for x in row])
        return rows


def _list(refresh=None):
    msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    return handle_message(msg, FakeIndex(), refresh)["result"]["tools"]


def _refresh_call(refresh=None):
    msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
           "params": {"name": "refresh_docs", "arguments": {}}}
    return handle_message(msg, FakeIndex(), refresh)["result"]


def test_tools_list_without_refresh():
    tools = _list()
    assert [t["name"] for t in tools] == ["search_docs"]
    assert "FastAPI" not in tools[0]["description"]


def test_tools_list_with_refresh():
    tools = _list(lambda: None)
    assert [t["name"] for t in tools] == ["search_docs", "refresh_docs"]
    assert list(tools[1]["inputSchema"]["properties"]) == ["force"]


def test_refresh_reports_changes():
    report = SyncReport(added=["a.md"], changed=["b.md"], removed=["c.md"], embedded=5, reused=7)
    res = _refresh_call(lambda: report)
    assert res["isError"] is False
    assert len(res["content"]) == 1
    assert res["content"][0]["text"].split("\n") == [
        "added 1 changed 1 removed 1 embedded 5 reused 7", "+ a.md", "~ b.md", "- c.md"]


def test_refresh_failure_is_reported_and_server_goes_on():
    def boom():
        raise ValueError("boom")

    lines = [
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
         "params": {"name": "refresh_docs", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ]
    out = io.StringIO()
    serve(FakeIndex(), io.StringIO("".join(json.dumps(m) + "\n" for m in lines)), out, refresh=boom)
    first, second = [json.loads(x) for x in out.getvalue().splitlines()]
    assert first["result"]["isError"] is True
    text = first["result"]["content"][0]["text"]
    assert text.startswith("refresh failed:") and "boom" in text
    assert len(second["result"]["tools"]) == 2


def test_refresh_without_function_is_unknown_tool():
    res = _refresh_call()
    assert res["isError"] is True
    assert "unknown tool" in res["content"][0]["text"]


def _session(index, refresh, calls):
    messages = [
        {"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": name, "arguments": args}}
        for n, (name, args) in enumerate(calls, 1)
    ]
    out = io.StringIO()
    serve(index, io.StringIO("".join(json.dumps(m) + "\n" for m in messages)), out, refresh=refresh)
    lines = out.getvalue().splitlines()
    return [json.loads(x)["result"]["content"][0]["text"] for x in lines]


def test_live_end_to_end(tmp_path, capsys):
    folder = tmp_path / "docs"
    folder.mkdir()
    (folder / "base.md").write_text("# Base\n\nnothing special here.\n", encoding="utf-8")
    captured = {}

    def capture(index, stdin, stdout, **kwargs):
        captured["index"], captured["kwargs"] = index, kwargs

    code = main(["mcp", "--live", "--corpus", str(folder), "--state", str(tmp_path / "state"),
                 "--retriever", "bm25"], mcp_serve=capture, embedder=FakeEmbedder())
    assert code == 0
    cap = capsys.readouterr()
    assert "added 1 changed 0 removed 0" in cap.err
    assert cap.out == ""
    refresh = captured["kwargs"]["refresh"]
    assert refresh is not None
    index = captured["index"]
    search = ("search_docs", {"query": "zanzibar"})
    refresh_call = ("refresh_docs", {})

    assert _session(index, refresh, [search]) == ["No fragments found."]
    (folder / "new.md").write_text("# New\n\nzanzibar is only here.\n", encoding="utf-8")
    found, report = None, None
    report, found = _session(index, refresh, [refresh_call, search])
    assert report.startswith("added 1")
    assert found.startswith("1. new.md")
    (folder / "new.md").unlink()
    report, found = _session(index, refresh, [refresh_call, search])
    assert report.startswith("added 0 changed 0 removed 1")
    assert found == "No fragments found."


def test_live_usage_errors(capsys):
    assert main(["mcp", "--live"]) == 2
    assert "usage" in capsys.readouterr().err
    assert main(["mcp", "--live", "--state", "s", "--cache", "x"]) == 2
    assert "usage" in capsys.readouterr().err


def test_mcp_without_live_has_no_refresh(tmp_path):
    folder = tmp_path / "docs"
    folder.mkdir()
    (folder / "a.md").write_text("# A\n\nalpha\n", encoding="utf-8")
    calls = []

    def capture(index, stdin, stdout):
        calls.append(index)

    assert main(["mcp", "--corpus", str(folder), "--cache", str(tmp_path / "c.npz")],
                mcp_serve=capture, embedder=FakeEmbedder()) == 0
    assert len(calls) == 1


def test_session_stdout_is_json_lines():
    out = io.StringIO()
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}]
    serve(FakeIndex(), io.StringIO(json.dumps(msgs[0]) + "\nnot json\n"), out, refresh=lambda: None)
    for line in out.getvalue().splitlines():
        json.loads(line)
