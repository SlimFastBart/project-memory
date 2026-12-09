import io
import json
import socket
from pathlib import Path

import pytest

import docsearch.cli as cli
from docsearch.cli import main
from docsearch.corpus import load_corpus
from docsearch.evalset import corpus_prefix, load_corpus_set, load_questions

ROOT = Path(__file__).resolve().parent.parent


def _write(path, items):
    path.write_text(json.dumps(items), encoding="utf-8")


def _make_root(tmp_path, name):
    corpus = tmp_path / "corpus" / name
    corpus.mkdir(parents=True)
    (corpus / "a.md").write_text("# Hints\n\nUse a type hint here.\n", encoding="utf-8")
    questions = tmp_path / "eval" / "questions"
    questions.mkdir(parents=True)
    q = {"question": "type hint", "files": ["a.md"]}
    _write(questions / f"{name}-questions.json", [{"id": "m1", **q}, {"id": "m2", **q}])
    _write(questions / f"{name}-holdout.json", [{"id": "h1", **q}])
    _write(questions / f"{name}-unanswerable.json", [{"id": "u1", "question": "moon?"}])
    return tmp_path


def test_load_questions_without_files_and_with_pages(tmp_path):
    p = tmp_path / "q.json"
    _write(p, [{"id": "u1", "question": "A?"}, {"id": "q1", "question": "B?", "files": ["x.pdf"], "pages": [3, 4]}])
    first, second = load_questions(p)
    assert (first.files, first.pages) == ((), ())
    assert second.pages == (3, 4)


def test_load_corpus_set_by_name(tmp_path):
    es = load_corpus_set("docker", _make_root(tmp_path, "docker") / "eval" / "questions")
    assert [q.id for q in es.main] == ["m1", "m2"]
    assert [q.id for q in es.holdout] == ["h1"]
    assert [q.id for q in es.unanswerable] == ["u1"]
    with pytest.raises(ValueError, match="unknown corpus 'nope'") as error:
        load_corpus_set("nope")
    assert "\n" not in str(error.value)


def test_eval_retrieval_by_corpus_name(tmp_path):
    root = _make_root(tmp_path, "docker")
    out = io.StringIO()
    args = ["eval-retrieval", "--corpus", "docker", "--out", str(tmp_path / "result.json")]
    assert main(args, out=out, root=root) == 0
    assert "Recall@5: 1.000" in out.getvalue()
    assert "Questions: 2" in out.getvalue()
    assert (tmp_path / "result-docker.json").is_file()
    assert not (tmp_path / "result.json").exists()


def test_eval_retrieval_defaults_to_fastapi(tmp_path):
    root = _make_root(tmp_path, "fastapi")
    out = io.StringIO()
    assert main(["eval-retrieval", "--out", str(tmp_path / "result.json")], out=out, root=root) == 0
    assert "Questions: 2" in out.getvalue()
    assert (tmp_path / "result.json").is_file()


def test_load_corpus_prefix(tmp_path):
    (tmp_path / "a.md").write_text("# A\n\ntext\n", encoding="utf-8")
    assert [d.path for d in load_corpus(tmp_path, prefix="x/")] == ["x/a.md"]
    assert [d.path for d in load_corpus(tmp_path)] == ["a.md"]


def test_corpus_prefix():
    assert corpus_prefix("ustawa") == "ustawa/"
    assert corpus_prefix("docker") == ""
    assert corpus_prefix(None) == ""


def test_docker_release_notes_are_gone():
    assert not (ROOT / "corpus" / "docker" / "compose" / "release-notes.md").exists()


def test_evaluation_by_name_opens_no_connection_and_uses_fake_runner(tmp_path, monkeypatch):
    def fail(*a, **k):
        raise AssertionError("real connection, model or server")

    monkeypatch.setattr(socket.socket, "connect", fail)
    monkeypatch.setattr(cli, "fastembed_embedder", fail)
    monkeypatch.setattr(cli, "fastembed_reranker", fail)
    monkeypatch.setattr(cli, "make_runner", fail)
    seen = {}

    def fake_eval(questions, unanswerable, index, runner, repeats, max_chars=None, engine="plain"):
        seen["ids"] = [q.id for q in questions + unanswerable]
        raise SystemExit  # stop before reporting

    monkeypatch.setattr(cli, "evaluate_answers", fake_eval)
    root = _make_root(tmp_path, "docker")
    with pytest.raises(SystemExit):
        main(["eval-answers", "--corpus", "docker"], runner=lambda prompt: None, out=io.StringIO(), root=root)
    assert seen["ids"] == ["m1", "m2", "u1"]
