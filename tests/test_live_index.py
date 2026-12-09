import pytest

from docsearch.chunking import chunk_corpus
from docsearch.corpus import load_corpus
from docsearch.live import LiveIndex
from docsearch.vectors import chunk_text

MAX_CHARS = 60
RETRIEVERS = ("bm25", "vector", "hybrid")


class FakeEmbedder:
    """Normalised letter counts; remembers every text it was given."""

    def __init__(self):
        self.texts = []

    def __call__(self, texts):
        self.texts.extend(texts)
        rows = []
        for text in texts:
            row = [float(text.lower().count(c)) for c in "abcdefghijklmnopqrstuvwxyz"]
            norm = sum(x * x for x in row) ** 0.5 or 1.0
            rows.append([x / norm for x in row])
        return rows


def _write(root, name, word):
    paragraphs = [f"{word} paragraph {i} talks about {word} and shared topics." for i in range(3)]
    (root / name).write_text(f"# {word}\n\n" + "\n\n".join(paragraphs) + "\n", encoding="utf-8")


@pytest.fixture
def folder(tmp_path):
    root = tmp_path / "docs"
    root.mkdir()
    for name, word in (("a.md", "alpha"), ("b.md", "bravo"), ("c.md", "charlie")):
        _write(root, name, word)
    return root


def _chunks(root, *paths):
    chunks = chunk_corpus(load_corpus(root), MAX_CHARS)
    return [c for c in chunks if not paths or c.doc_path in paths]


def _index(state=None, embedder=None, model="m1", prefix=""):
    return LiveIndex(embedder or FakeEmbedder(), model, state, prefix, MAX_CHARS)


def test_first_sync_adds_everything(folder, tmp_path):
    state = tmp_path / "state"
    report = _index(state).sync(folder)
    assert all(len(_chunks(folder, p)) >= 2 for p in ("a.md", "b.md", "c.md"))
    assert report.added == ["a.md", "b.md", "c.md"]
    assert report.changed == [] and report.removed == []
    assert report.embedded == len(_chunks(folder)) and report.reused == 0
    assert (state / "manifest.json").is_file() and (state / "vectors.npz").is_file()


def test_unchanged_folder_embeds_nothing(folder):
    embedder = FakeEmbedder()
    index = _index(embedder=embedder)
    index.sync(folder)
    embedder.texts.clear()
    report = index.sync(folder)
    assert (report.added, report.changed, report.removed) == ([], [], [])
    assert report.embedded == 0 and report.reused == len(_chunks(folder))
    assert embedder.texts == []


def test_added_file_is_the_only_one_embedded(folder):
    embedder = FakeEmbedder()
    index = _index(embedder=embedder)
    index.sync(folder)
    old = len(_chunks(folder))
    embedder.texts.clear()
    _write(folder, "d.md", "delta")
    report = index.sync(folder)
    new = _chunks(folder, "d.md")
    assert report.added == ["d.md"] and report.changed == [] and report.removed == []
    assert report.embedded == len(new) and report.reused == old
    assert embedder.texts == [chunk_text(c) for c in new]


def test_edited_file_replaces_its_chunks(folder):
    index = _index()
    index.sync(folder)
    _write(folder, "b.md", "zulu")
    report = index.sync(folder)
    assert report.changed == ["b.md"] and report.added == [] and report.removed == []
    assert report.embedded == len(_chunks(folder, "b.md"))
    assert all(r.chunk.doc_path != "b.md" for r in index.search("bravo", retriever="bm25"))
    assert index.search("zulu", retriever="bm25")[0].chunk.doc_path == "b.md"


def test_deleted_file_leaves_no_result(folder):
    index = _index()
    index.sync(folder)
    (folder / "b.md").unlink()
    report = index.sync(folder)
    assert report.removed == ["b.md"] and report.added == [] and report.changed == []
    assert report.embedded == 0
    for retriever in RETRIEVERS:
        results = index.search("bravo shared topics", limit=100, retriever=retriever)
        assert results
        assert all(r.chunk.doc_path != "b.md" for r in results)


def test_incremental_sync_equals_a_fresh_build(folder, tmp_path):
    state = tmp_path / "state"
    _index(state).sync(folder)
    _write(folder, "d.md", "delta")
    _index(state).sync(folder)
    _write(folder, "a.md", "zulu")
    _index(state).sync(folder)
    (folder / "c.md").unlink()
    incremental = _index(state)
    incremental.sync(folder)
    fresh = _index()
    fresh.sync(folder)
    assert incremental.chunks == fresh.chunks
    for query in ("shared topics", "zulu paragraph 1", "delta and bravo"):
        for retriever in RETRIEVERS:
            got = incremental.search(query, retriever=retriever)
            want = fresh.search(query, retriever=retriever)
            assert want
            assert [r.chunk.id for r in got] == [r.chunk.id for r in want]
            assert [r.score for r in got] == pytest.approx([r.score for r in want], abs=1e-6)


def test_state_is_reused_by_a_new_index(folder, tmp_path):
    state = tmp_path / "state"
    _index(state).sync(folder)
    embedder = FakeEmbedder()
    index = _index(state, embedder)
    report = index.sync(folder)
    assert report.embedded == 0 and embedder.texts == []
    assert index.search("alpha")
    assert embedder.texts == ["alpha"]


def test_other_model_name_rebuilds_everything(folder, tmp_path):
    state = tmp_path / "state"
    _index(state).sync(folder)
    report = _index(state, model="m2").sync(folder)
    assert report.added == ["a.md", "b.md", "c.md"]
    assert report.embedded == len(_chunks(folder)) and report.reused == 0


@pytest.mark.parametrize(
    "damage",
    [
        lambda s: (s / "manifest.json").write_text("{not json", encoding="utf-8"),
        lambda s: (s / "vectors.npz").unlink(),
        lambda s: (s / "vectors.npz").write_bytes(b"garbage"),
        lambda s: (s / "manifest.json").write_text('{"model_name": "m1", "documents": {}}', encoding="utf-8"),
    ],
    ids=["bad-json", "no-vectors", "bad-vectors", "ids-mismatch"],
)
def test_damaged_state_rebuilds_everything(folder, tmp_path, damage):
    state = tmp_path / "state"
    _index(state).sync(folder)
    damage(state)
    report = _index(state).sync(folder)
    assert report.added == ["a.md", "b.md", "c.md"]
    assert report.embedded == len(_chunks(folder))


def test_prefix_is_on_reported_and_result_paths(folder):
    index = _index(prefix="x/")
    report = index.sync(folder)
    assert report.added == ["x/a.md", "x/b.md", "x/c.md"]
    for retriever in RETRIEVERS:
        results = index.search("alpha", retriever=retriever)
        assert results
        assert all(r.chunk.doc_path.startswith("x/") for r in results)
