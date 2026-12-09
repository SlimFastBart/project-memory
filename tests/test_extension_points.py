"""Walks each extension point of docs/ARCHITECTURE.md section 4 once, with a tiny real implementation.

The page labels the points (a) model backend, (b) retriever, (c) file type, (d) corpus.
"""
from fastapi.testclient import TestClient

import docsearch.api as api
import docsearch.corpus as corpus_module
from docsearch.api import create_app
from docsearch.ask import REFUSAL, ModelAnswer, ask
from docsearch.bm25 import Bm25Index, Result
from docsearch.chunking import Chunk, chunk_corpus
from docsearch.corpus import Document, load_corpus


def _chunk(doc, headings, text):
    return Chunk(f"{doc}#0", doc, "T", tuple(headings), text)


class KeywordIndex:
    """A retriever with only search(query, limit) -> list[Result]."""

    def __init__(self, chunks):
        self.chunks = chunks
        self.calls = []

    def search(self, query, limit):
        self.calls.append((query, limit))
        words = query.lower().split()
        hits = [c for c in self.chunks if any(w in c.text.lower() for w in words)]
        return [Result(c, 1.0) for c in hits[:limit]]


def _app(index, runner, **kw):
    kw.setdefault("which", lambda name: None)
    kw.setdefault("list_models", lambda: [])
    return TestClient(create_app(index, runner, **kw))


# (a) another model backend ------------------------------------------------------------------

def test_a_new_runner_works_through_ask_and_through_create_app(monkeypatch):
    monkeypatch.delenv("DOCSEARCH_MODEL", raising=False)
    prompts = []

    def runner(prompt):  # Callable[[str], ModelAnswer]
        prompts.append(prompt)
        return ModelAnswer("Alpha is first [1].", 0.5, 2.0)

    index = KeywordIndex([_chunk("a.md", ("Intro",), "alpha is first")])
    reply = ask("alpha", index, runner)
    assert reply.answer == "Alpha is first [1]."
    assert [r.chunk.doc_path for r in reply.sources] == ["a.md"]
    assert (reply.cost_usd, reply.seconds) == (0.5, 2.0)
    assert "alpha is first" in prompts[0]

    body = _app(index, runner).post("/ask", json={"question": "alpha"}).json()
    assert body["answer"] == "Alpha is first [1]."
    assert [s["path"] for s in body["sources"]] == ["a.md"]
    assert body["cost_usd"] == 0.5


def test_a_runner_factory_builds_the_runner_of_a_listed_model(monkeypatch):
    monkeypatch.delenv("DOCSEARCH_MODEL", raising=False)
    built = []

    def factory(model_id):
        built.append(model_id)
        return lambda prompt: ModelAnswer(f"From {model_id} [1].", 0.0, 0.1)

    index = KeywordIndex([_chunk("a.md", ("Intro",), "alpha")])
    client = _app(
        index,
        lambda prompt: ModelAnswer("Default runner [1].", 0.0, 0.1),
        list_models=lambda: ["alpha", "beta"],
        runner_factory=factory,
    )
    listed = client.get("/backends").json()
    assert [o["id"] for o in listed["options"]] == ["ollama:alpha", "ollama:beta"]
    assert listed["default"] == "ollama:alpha"
    # the default model uses the injected runner, another listed model goes through the factory
    assert client.post("/ask", json={"question": "alpha"}).json()["answer"] == "Default runner [1]."
    other = client.post("/ask", json={"question": "alpha", "model": "ollama:beta"}).json()
    assert other["answer"] == "From ollama:beta [1]." and other["model"] == "ollama:beta"
    assert built == ["ollama:beta"]
    assert client.post("/ask", json={"question": "alpha", "model": "ollama:nope"}).status_code == 400


# (b) another retriever ----------------------------------------------------------------------

def test_b_search_only_class_works_through_ask_and_create_app():
    chunk = _chunk("doc.pdf", ("doc", "Page 3"), "beta fact here")
    index = KeywordIndex([chunk])
    runner = lambda prompt: ModelAnswer("Beta [1].", 0.0, 0.1)

    reply = ask("beta", index, runner, limit=2)
    assert [r.chunk for r in reply.sources] == [chunk]
    assert index.calls == [("beta", 2)]
    assert ask("zzz", index, runner).refused  # no results: refusal, model not needed
    assert ask("zzz", index, runner).answer == REFUSAL

    client = _app(index, runner)
    hit = client.get("/search", params={"q": "beta"}).json()["results"][0]
    assert (hit["path"], hit["heading"], hit["page"]) == ("doc.pdf", "doc > Page 3", 3)
    source = client.post("/ask", json={"question": "beta"}).json()["sources"][0]
    assert (source["path"], source["page"]) == ("doc.pdf", 3)


# (c) another file type ----------------------------------------------------------------------

def test_c_new_file_type_through_corpus_files_and_read_document(tmp_path, monkeypatch):
    (tmp_path / "a.md").write_text("# A\n\nmarkdown text\n", encoding="utf-8")
    (tmp_path / "notes.kv").write_text("color=blue\nsize=large\n", encoding="utf-8")
    assert [d.path for d in load_corpus(tmp_path)] == ["a.md"]  # not found before the change

    original_files, original_read = corpus_module.corpus_files, corpus_module.read_document

    def corpus_files(root):  # which files are found
        found = original_files(root)
        return found + [f for f in root.rglob("*.kv") if f.is_file()]

    def read_document(root, file, prefix=""):  # how one is read: a Document with "##" headings
        if file.suffix.lower() != ".kv":
            return original_read(root, file, prefix)
        pairs = [line.split("=", 1) for line in file.read_text(encoding="utf-8").splitlines()]
        text = f"# {file.stem}\n\n" + "".join(f"## {k}\n\n{v}\n\n" for k, v in pairs)
        return Document(prefix + file.relative_to(root).as_posix(), file.stem, text)

    # load_corpus calls both names from the module, so replacing them is what "change" means
    monkeypatch.setattr(corpus_module, "corpus_files", corpus_files)
    monkeypatch.setattr(corpus_module, "read_document", read_document)
    docs = load_corpus(tmp_path)
    assert [d.path for d in docs] == ["a.md", "notes.kv"]
    chunks = chunk_corpus(docs)
    kv = [c for c in chunks if c.doc_path == "notes.kv"]
    assert [c.headings for c in kv] == [("notes", "color"), ("notes", "size")]
    found = Bm25Index(chunks).search("blue", 3)
    assert found[0].chunk.doc_path == "notes.kv"

    # the upload rule is a separate list: the new type is still refused by /upload
    assert ".kv" not in api.UPLOAD_EXTENSIONS
    client = _app(
        KeywordIndex([]), lambda p: ModelAnswer("", 0, 0), uploads={"dir": tmp_path / "up", "sync": lambda: None}
    )
    assert client.post("/upload", params={"name": "notes.kv"}, content=b"x=1").status_code == 400


# (d) another corpus -------------------------------------------------------------------------

def test_d_second_corpus_selected_by_name_and_unknown_is_400():
    first = KeywordIndex([_chunk("one.md", ("H",), "alpha in one")])
    second = KeywordIndex([_chunk("two.md", ("H",), "alpha in two")])
    corpora = {"first": {"index": first, "title": "First"}, "second": {"index": second}}
    runner = lambda prompt: ModelAnswer("Answer [1].", 0.0, 0.1)
    client = _app(first, runner, corpora=corpora)

    listed = client.get("/corpora").json()
    assert [c["name"] for c in listed["corpora"]] == ["first", "second"]
    assert listed["default"] == "first"

    def paths(body, key):
        return [x["path"] for x in body[key]]

    assert paths(client.get("/search", params={"q": "alpha"}).json(), "results") == ["one.md"]
    assert paths(client.get("/search", params={"q": "alpha", "corpus": "second"}).json(), "results") == ["two.md"]
    assert paths(client.post("/ask", json={"question": "alpha"}).json(), "sources") == ["one.md"]
    assert paths(client.post("/ask", json={"question": "alpha", "corpus": "second"}).json(), "sources") == ["two.md"]
    assert client.get("/search", params={"q": "alpha", "corpus": "nope"}).status_code == 400
    assert client.post("/ask", json={"question": "alpha", "corpus": "nope"}).status_code == 400
