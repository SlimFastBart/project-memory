import io
import json
import subprocess

from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.evalset import Question
from docsearch.metrics import evaluate_retrieval, recall_at_k, reciprocal_rank


def results(*paths):
    return [Result(Chunk(f"{p}#{i}", p, "T", (), "x"), 1.0) for i, p in enumerate(paths)]


def test_recall_at_k():
    ranked = ["a", "b", "c", "d", "g"]
    assert recall_at_k(ranked, {"c"}, 3) == 1.0
    assert recall_at_k(ranked, {"g"}, 3) == 0.0
    assert recall_at_k(ranked, {"a"}, 0) == 0.0
    assert recall_at_k(ranked, {"a"}, -1) == 0.0


def test_reciprocal_rank():
    ranked = ["a", "b", "c", "d", "g"]
    assert reciprocal_rank(ranked, {"a"}) == 1.0
    assert reciprocal_rank(ranked, {"b"}) == 0.5
    assert reciprocal_rank(ranked, {"g"}) == 0.2
    assert reciprocal_rank(ranked, {"zzz"}) == 0.0
    assert reciprocal_rank(ranked, {"g"}, max_rank=4) == 0.0


def test_evaluate_retrieval_with_fake_search():
    qs = [
        Question("q1", "one", ("a.md",)),
        Question("q2", "two", ("b.md",)),
        Question("q3", "three", ("c.md",)),
    ]
    table = {
        "one": results("a.md", "x.md"),
        "two": results("x.md", "a.md", "b.md"),
        "three": results("x.md", "y.md"),
    }
    calls = []

    def search(text, limit):
        calls.append(limit)
        return table[text]

    rep = evaluate_retrieval(qs, search)
    assert rep.questions == 3
    assert rep.recall_at_5 == 2 / 3
    assert abs(rep.mrr - (1 + 1 / 3) / 3) < 1e-9
    assert rep.misses == ["q3"]
    assert calls == [10, 10, 10]
    empty = evaluate_retrieval([], search)
    assert (empty.recall_at_5, empty.mrr, empty.questions, empty.misses) == (0.0, 0.0, 0, [])


def make_dirs(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.md").write_text("# Hints\n\nUse a type hint here.\n", encoding="utf-8")
    (corpus / "b.md").write_text("# Other\n\nnothing at all\n", encoding="utf-8")
    ev = tmp_path / "eval"
    ev.mkdir()
    (ev / "questions.json").write_text(
        json.dumps([{"id": "m1", "question": "type hint", "files": ["a.md"]}]), encoding="utf-8"
    )
    (ev / "holdout.json").write_text(
        json.dumps([{"id": "h1", "question": "type hint", "files": ["b.md"]}]), encoding="utf-8"
    )
    return corpus, ev


def test_main_eval_retrieval_prints_and_writes_json(tmp_path):
    corpus, ev = make_dirs(tmp_path)
    f = tmp_path / "out.json"
    buf = io.StringIO()
    code = main(["eval-retrieval", "--corpus", str(corpus), "--eval", str(ev), "--out", str(f)], out=buf)
    assert code == 0
    text = buf.getvalue()
    assert "Recall@5: 1.000" in text
    assert "MRR: 1.000" in text
    assert "Questions: 1" in text
    data = json.loads(f.read_text(encoding="utf-8"))
    assert data["recall_at_5"] == 1.0
    assert data["mrr"] == 1.0
    assert data["questions"] == 1
    assert data["misses"] == []


def test_main_eval_retrieval_sets(tmp_path, capsys):
    corpus, ev = make_dirs(tmp_path)
    buf = io.StringIO()
    code = main(["eval-retrieval", "--set", "holdout", "--corpus", str(corpus), "--eval", str(ev)], out=buf)
    assert code == 0
    assert "Questions: 1" in buf.getvalue()
    assert "Missed: " in buf.getvalue()
    code = main(["eval-retrieval", "--set", "nope", "--corpus", str(corpus), "--eval", str(ev)], out=io.StringIO())
    assert code == 2
    assert "usage: python -m docsearch eval-retrieval" in capsys.readouterr().err


def test_eval_retrieval_starts_no_process(tmp_path, monkeypatch):
    def fail(*a, **k):
        raise AssertionError("process started")

    monkeypatch.setattr(subprocess, "run", fail)
    monkeypatch.setattr(subprocess, "Popen", fail)
    corpus, ev = make_dirs(tmp_path)
    assert main(["eval-retrieval", "--corpus", str(corpus), "--eval", str(ev)], out=io.StringIO()) == 0
