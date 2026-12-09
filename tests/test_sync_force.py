import io
import os

from docsearch import cli
from docsearch.cli import main
from docsearch.live import LiveIndex, SyncReport
from docsearch.mcp_server import handle_message

MAX_CHARS = 60


class FakeEmbedder:
    def __init__(self):
        self.texts = []

    def __call__(self, texts):
        self.texts.extend(texts)
        return [[float(t.lower().count(c)) for c in "abcdefghijklmnopqrstuvwxyz"] for t in texts]


class FakeIndex:
    def search(self, query, limit):
        return []


def make_folder(tmp_path):
    root = tmp_path / "docs"
    root.mkdir()
    (root / "a.md").write_text("# alpha\n\nalpha one.\n", encoding="utf-8")
    (root / "b.md").write_text("# bravo\n\nbravo one.\n", encoding="utf-8")
    return root


def nothing(report):
    return (report.added, report.changed, report.removed) == ([], [], [])


def test_force_finds_change_with_same_size_and_mtime(tmp_path):
    folder = make_folder(tmp_path)
    embedder = FakeEmbedder()
    index = LiveIndex(embedder, "m1", None, "", MAX_CHARS)
    index.sync(folder)
    a = folder / "a.md"
    before = a.stat()
    a.write_text("# alpha\n\nomega one.\n", encoding="utf-8")
    assert a.stat().st_size == before.st_size
    os.utime(a, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert a.stat().st_mtime_ns == before.st_mtime_ns

    assert nothing(index.sync(folder))
    embedder.texts.clear()
    report = index.sync(folder, force=True)
    assert report.changed == ["a.md"] and report.embedded > 0
    assert any("omega" in t for t in embedder.texts)


def test_force_on_unchanged_folder_embeds_nothing(tmp_path):
    folder = make_folder(tmp_path)
    embedder = FakeEmbedder()
    index = LiveIndex(embedder, "m1", None, "", MAX_CHARS)
    index.sync(folder)
    embedder.texts.clear()
    report = index.sync(folder, force=True)
    assert nothing(report) and report.embedded == 0 and embedder.texts == []


def _refresh_call(refresh, arguments):
    msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
           "params": {"name": "refresh_docs", "arguments": arguments}}
    return handle_message(msg, FakeIndex(), refresh)["result"]


def test_refresh_docs_force_true_passes_force():
    calls = []

    def refresh(**kwargs):
        calls.append(kwargs)
        return SyncReport([], [], [], 0, 0)

    assert _refresh_call(refresh, {"force": True})["isError"] is False
    assert _refresh_call(refresh, {})["isError"] is False
    assert _refresh_call(refresh, {"force": False})["isError"] is False
    assert calls == [{"force": True}, {}, {}]


def test_refresh_docs_non_boolean_force_is_error():
    calls = []
    res = _refresh_call(lambda **k: calls.append(k), {"force": "yes"})
    assert res["isError"] is True
    assert res["content"][0]["text"] == "force must be true or false"
    assert calls == []


def test_tools_list_shows_force_property():
    msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    tools = handle_message(msg, FakeIndex(), lambda: None)["result"]["tools"]
    schema = tools[1]["inputSchema"]
    assert tools[1]["name"] == "refresh_docs"
    assert schema["properties"]["force"]["type"] == "boolean"
    assert "required" not in schema


def test_sync_command_force_reaches_live_index(tmp_path, monkeypatch):
    folder = make_folder(tmp_path)
    seen = []
    real = LiveIndex.sync

    def spy(self, root, force=False):
        seen.append(force)
        return real(self, root, force=force)

    monkeypatch.setattr(cli.LiveIndex, "sync", spy)
    args = ["sync", "--corpus", str(folder), "--state", str(tmp_path / "state")]
    assert main(args, out=io.StringIO(), embedder=FakeEmbedder()) == 0
    assert main(args + ["--force"], out=io.StringIO(), embedder=FakeEmbedder()) == 0
    assert seen == [False, True]


def test_mcp_live_refresh_passes_force(tmp_path, monkeypatch):
    folder = make_folder(tmp_path)
    seen = []
    real = LiveIndex.sync

    def spy(self, root, force=False):
        seen.append(force)
        return real(self, root, force=force)

    monkeypatch.setattr(cli.LiveIndex, "sync", spy)
    captured = {}

    def capture(index, stdin, stdout, **kwargs):
        captured.update(kwargs)

    assert main(["mcp", "--live", "--corpus", str(folder), "--state", str(tmp_path / "state"),
                 "--retriever", "bm25"], mcp_serve=capture, embedder=FakeEmbedder()) == 0
    captured["refresh"]()
    captured["refresh"](force=True)
    assert seen == [False, False, True]
