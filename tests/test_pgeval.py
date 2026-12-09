import io
import json

import numpy as np

from docsearch.cli import main
from docsearch.report import load_retrieval_rows


class FakeConn:
    def __init__(self):
        self.calls = 0

    def execute(self, sql, params=None):
        self.calls += 1
        return self

    def fetchall(self):
        return [(1, "a.md", "Hints", "Use a type hint here.", 0.1)]


def fake_embedder(texts):
    return np.ones((len(texts), 2), dtype=np.float32)


def make_eval(tmp_path):
    ev = tmp_path / "eval"
    ev.mkdir()
    (ev / "questions.json").write_text(
        json.dumps([{"id": "m1", "question": "type hint", "files": ["a.md"]}]), encoding="utf-8"
    )
    (ev / "holdout.json").write_text("[]", encoding="utf-8")
    return ev


def run(tmp_path, extra):
    ev = make_eval(tmp_path) if not (tmp_path / "eval").exists() else tmp_path / "eval"
    out_file = tmp_path / "pg.json"
    seen = []
    conn = FakeConn()

    def connect(dsn):
        seen.append(dsn)
        return conn

    argv = ["eval-retrieval", "--retriever", "pgvector", "--eval", str(ev), "--out", str(out_file), *extra]
    code = main(argv, out=io.StringIO(), embedder=fake_embedder, connect=connect)
    return code, seen, out_file, conn


def test_pgvector_eval_builds_retriever_with_dsn_and_writes_result(tmp_path):
    code, seen, out_file, conn = run(tmp_path, ["--dsn", "postgresql://x"])
    assert code == 0
    assert seen == ["postgresql://x"]
    assert conn.calls > 0
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["recall_at_5"] == 1.0 and data["mrr"] == 1.0


def test_pgvector_eval_dsn_from_environment_or_error(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("DOCSEARCH_DSN", raising=False)
    code, seen, out_file, _ = run(tmp_path, [])
    assert code != 0 and seen == [] and not out_file.exists()
    assert len(capsys.readouterr().err.strip().splitlines()) == 1
    monkeypatch.setenv("DOCSEARCH_DSN", "postgresql://env")
    code, seen, out_file, _ = run(tmp_path, [])
    assert code == 0 and seen == ["postgresql://env"] and out_file.exists()


def test_report_lists_pgvector_after_vectors_only_when_file_exists(tmp_path):
    for name in ("baseline-main.json", "vector-main.json", "hybrid-main.json"):
        (tmp_path / name).write_text('{"recall_at_5": 0.5, "mrr": 0.4}', encoding="utf-8")
    assert "pgvector" not in [r.name for r in load_retrieval_rows(tmp_path)]
    (tmp_path / "pgvector-main.json").write_text('{"recall_at_5": 0.6, "mrr": 0.5}', encoding="utf-8")
    names = [r.name for r in load_retrieval_rows(tmp_path)]
    assert names == ["BM25", "Vectors", "pgvector", "Hybrid RRF"]
