import numpy as np

from docsearch.chunking import Chunk
from docsearch.vectors import VectorIndex


class Fake:
    def __init__(self):
        self.calls = []

    def __call__(self, texts):
        self.calls.append(list(texts))
        return [[float(t.count(c)) for c in "abc"] for t in texts]


CHUNKS = [Chunk("a#0", "a", "T", (), "aaa"), Chunk("b#0", "b", "T", (), "bbb")]


def stored_model(path):
    with np.load(path) as data:
        return str(data["model"]) if "model" in data.files else None


def test_same_model_reuses_cache_silently(tmp_path, capsys):
    path = tmp_path / "v.npz"
    VectorIndex.load_or_build(path, CHUNKS, Fake(), "A")
    fake = Fake()
    index = VectorIndex.load_or_build(path, CHUNKS, fake, "A")
    assert fake.calls == [] and len(index.chunks) == 2
    assert capsys.readouterr().err == ""


def test_other_model_rebuilds_once_and_rewrites(tmp_path, capsys):
    path = tmp_path / "v.npz"
    VectorIndex.load_or_build(path, CHUNKS, Fake(), "A")
    capsys.readouterr()
    fake = Fake()
    VectorIndex.load_or_build(path, CHUNKS, fake, "B")
    assert fake.calls
    err = capsys.readouterr().err
    assert err.count("\n") == 1
    assert err == f"docsearch: vector cache {path} was built with A, rebuilding for B\n"
    assert stored_model(path) == "B"
    again = Fake()
    VectorIndex.load_or_build(path, CHUNKS, again, "B")
    assert again.calls == [] and capsys.readouterr().err == ""


def test_cache_without_model_name_rebuilds_once(tmp_path, capsys):
    path = tmp_path / "v.npz"
    VectorIndex(CHUNKS, Fake()).save(path)  # old format: no model name
    assert stored_model(path) is None
    fake = Fake()
    VectorIndex.load_or_build(path, CHUNKS, fake, "A")
    assert fake.calls
    err = capsys.readouterr().err
    assert err == f"docsearch: vector cache {path} was built with unknown, rebuilding for A\n"
    again = Fake()
    VectorIndex.load_or_build(path, CHUNKS, again, "A")
    assert again.calls == [] and capsys.readouterr().err == ""
