import io
import json

from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.mcp_server import handle_message, serve


class FakeIndex:
    def __init__(self, results):
        self.results = results
        self.calls = []

    def search(self, query, limit):
        self.calls.append((query, limit))
        return self.results[:limit]


def _chunk(i):
    return Chunk(f"c{i}", f"docs/f{i}.md", "T", ("Top", f"Sub{i}"), f"text {i}")


def _call(index, arguments, name="search_docs"):
    msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
           "params": {"name": name, "arguments": arguments}}
    return handle_message(msg, index)["result"]


def test_initialize_and_initialized():
    r = handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"protocolVersion": "2025-03-26"}}, FakeIndex([]))
    assert r["id"] == 1
    assert r["result"]["protocolVersion"] == "2025-03-26"
    assert r["result"]["capabilities"] == {"tools": {}}
    assert r["result"]["serverInfo"] == {"name": "docsearch", "version": "0.1.0"}
    default = handle_message({"id": 2, "method": "initialize"}, FakeIndex([]))
    assert default["result"]["protocolVersion"] == "2024-11-05"
    assert handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"},
                          FakeIndex([])) is None


def test_tools_list():
    r = handle_message({"id": 3, "method": "tools/list"}, FakeIndex([]))
    tools = r["result"]["tools"]
    assert [t["name"] for t in tools] == ["search_docs"]
    schema = tools[0]["inputSchema"]
    assert schema["type"] == "object"
    assert schema["required"] == ["query"]
    assert schema["properties"]["query"]["type"] == "string"
    assert schema["properties"]["limit"]["type"] == "integer"
    assert tools[0]["description"]


def test_tools_call_returns_numbered_fragments():
    index = FakeIndex([Result(_chunk(1), 1.0), Result(_chunk(2), 0.5)])
    res = _call(index, {"query": "x"})
    assert res["isError"] is False
    text = res["content"][0]["text"]
    assert res["content"][0]["type"] == "text"
    assert "1. docs/f1.md" in text and "2. docs/f2.md" in text
    assert "Top > Sub1" in text and "text 2" in text
    assert index.calls == [("x", 5)]
    empty = _call(FakeIndex([]), {"query": "x", "limit": 3})
    assert empty == {"content": [{"type": "text", "text": "No fragments found."}],
                     "isError": False}


def test_bad_arguments_are_tool_errors():
    index = FakeIndex([Result(_chunk(1), 1.0)])
    for args in ({}, {"query": 5}, {"query": "x", "limit": 0}, {"query": "x", "limit": 11},
                 {"query": "x", "limit": "3"}):
        assert _call(index, args)["isError"] is True
    assert _call(index, {"query": "x"}, name="other")["isError"] is True
    assert index.calls == []


def test_unknown_method_and_invalid_json():
    r = handle_message({"id": 9, "method": "nope"}, FakeIndex([]))
    assert r["error"]["code"] == -32601 and r["id"] == 9
    out = io.StringIO()
    inp = io.StringIO('not json\n{"jsonrpc":"2.0","id":4,"method":"nope"}\n')
    serve(FakeIndex([]), inp, out)
    lines = [json.loads(x) for x in out.getvalue().splitlines()]
    assert lines[0]["error"]["code"] == -32700 and lines[0]["id"] is None
    assert lines[1]["error"]["code"] == -32601 and lines[1]["id"] == 4


def test_serve_writes_one_line_per_response():
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize"},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "search_docs", "arguments": {"query": "x"}}},
    ]
    inp = io.StringIO("\n\n".join(json.dumps(m) for m in msgs) + "\n")
    out = io.StringIO()
    serve(FakeIndex([]), inp, out)
    lines = out.getvalue().splitlines()
    assert [json.loads(x)["id"] for x in lines] == [1, 2, 3]
    assert out.getvalue().endswith("\n")


def test_main_mcp_calls_serve_once(tmp_path, capsys):
    (tmp_path / "a.md").write_text("# A\n\nhello world\n", encoding="utf-8")
    calls = []
    code = main(["mcp", "--corpus", str(tmp_path), "--retriever", "bm25"],
                mcp_serve=lambda index, i, o: calls.append(index))
    assert code == 0
    assert len(calls) == 1
    assert capsys.readouterr().out == ""


def test_no_process_or_model_used():
    import docsearch.mcp_server as m

    src = open(m.__file__, encoding="utf-8").read()
    assert "subprocess" not in src and "anthropic" not in src and "fastembed" not in src
