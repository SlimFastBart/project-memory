import json
import os

import pytest

from docsearch import live
from docsearch.live import LiveIndex

MAX_CHARS = 60


class FakeEmbedder:
    def __init__(self):
        self.texts = []

    def __call__(self, texts):
        self.texts.extend(texts)
        return [[float(t.lower().count(c)) for c in "abcdefghijklmnopqrstuvwxyz"] for t in texts]


@pytest.fixture
def folder(tmp_path):
    root = tmp_path / "docs"
    root.mkdir()
    for name, word in (("a.md", "alpha"), ("b.md", "bravo")):
        (root / name).write_text(f"# {word}\n\n{word} one.\n\n{word} two.\n", encoding="utf-8")
    return root


@pytest.fixture
def counts(monkeypatch):
    calls = {"read": 0, "hash": 0}
    real_read, real_hash = live.read_document, live._digest

    def read(*a, **k):
        calls["read"] += 1
        return real_read(*a, **k)

    def digest(text):
        calls["hash"] += 1
        return real_hash(text)

    monkeypatch.setattr(live, "read_document", read)
    monkeypatch.setattr(live, "_digest", digest)
    return calls


def make(state=None, embedder=None):
    return LiveIndex(embedder or FakeEmbedder(), "m1", state, "", MAX_CHARS)


def nothing(report):
    return (report.added, report.changed, report.removed) == ([], [], [])


def test_unchanged_folder_reads_nothing(folder, counts):
    index = make()
    index.sync(folder)
    counts.update(read=0, hash=0)
    report = index.sync(folder)
    assert counts == {"read": 0, "hash": 0}
    assert nothing(report) and report.embedded == 0 and report.reused > 0


def test_size_change_mtime_change_and_touch(folder, counts):
    embedder = FakeEmbedder()
    index = make(embedder=embedder)
    index.sync(folder)
    a = folder / "a.md"

    a.write_text("# alpha\n\nalpha one changed longer.\n", encoding="utf-8")
    assert index.sync(folder).changed == ["a.md"]

    # same size, different bytes, different mtime
    before = a.stat()
    a.write_text(a.read_text(encoding="utf-8").replace("changed", "CHANGED"), encoding="utf-8")
    assert a.stat().st_size == before.st_size
    os.utime(a, ns=(before.st_atime_ns, before.st_mtime_ns + 5_000_000_000))
    assert index.sync(folder).changed == ["a.md"]

    # touch: same bytes, new mtime
    embedder.texts.clear()
    stat = a.stat()
    os.utime(a, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000))
    counts.update(read=0, hash=0)
    report = index.sync(folder)
    assert nothing(report) and embedder.texts == [] and counts["read"] == 1
    # the stored mtime was refreshed: the next sync reads nothing
    counts.update(read=0, hash=0)
    index.sync(folder)
    assert counts == {"read": 0, "hash": 0}


def test_old_manifest_is_hashed_once(folder, tmp_path, counts):
    state = tmp_path / "state"
    make(state).sync(folder)
    manifest = json.loads((state / "manifest.json").read_text(encoding="utf-8"))
    for entry in manifest["documents"].values():
        del entry["size"], entry["mtime_ns"]
    (state / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    embedder = FakeEmbedder()
    index = make(state, embedder)
    counts.update(read=0, hash=0)
    report = index.sync(folder)
    assert counts["hash"] == 2 and nothing(report) and embedder.texts == []
    counts.update(read=0, hash=0)
    index.sync(folder)
    assert counts == {"read": 0, "hash": 0}
    saved = json.loads((state / "manifest.json").read_text(encoding="utf-8"))
    assert all("size" in e and "mtime_ns" in e for e in saved["documents"].values())


def test_added_and_removed_files_are_reported(folder):
    index = make()
    index.sync(folder)
    (folder / "c.md").write_text("# charlie\n\ncharlie text.\n", encoding="utf-8")
    (folder / "b.md").unlink()
    report = index.sync(folder)
    assert report.added == ["c.md"] and report.removed == ["b.md"] and report.changed == []
    assert index.contains("c.md") and not index.contains("b.md")
