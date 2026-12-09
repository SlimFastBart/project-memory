import subprocess
import sys

from docsearch import pgstore
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.cli import main
from docsearch.pgretriever import PgIndex


class FakeConn:
    def __init__(self, rows=()):
        self.sql = []
        self.rows = list(rows)
        self.commits = 0

    def execute(self, sql, params=None):
        self.sql.append((sql, params))
        return self

    def fetchall(self):
        return self.rows

    def commit(self):
        self.commits += 1


def _chunk(path, n=0):
    return Chunk(f"{path}#{n}", path, "T", ("A", "B"), f"text {path}")


def test_create_schema_issues_extension_table_and_hnsw_index():
    conn = FakeConn()
    pgstore.create_schema(conn, 384)
    text = "\n".join(s for s, _ in conn.sql)
    assert "CREATE EXTENSION IF NOT EXISTS vector" in text
    assert "vector(384)" in text and "CREATE TABLE" in text
    assert "hnsw" in text and "vector_cosine_ops" in text


def test_upsert_deletes_by_source_then_inserts_and_counts():
    conn = FakeConn()
    chunks = [_chunk("a.md", 0), _chunk("a.md", 1), _chunk("b.md")]
    n = pgstore.upsert_chunks(conn, chunks, [[1.0, 0.0]] * 3)
    assert n == 3
    kinds = [s.split()[0] for s, _ in conn.sql]
    assert kinds == ["DELETE", "DELETE", "INSERT", "INSERT", "INSERT"]
    assert conn.sql[0][1] == ("a.md",)


def test_search_uses_cosine_operator_passes_k_and_converts_distance():
    conn = FakeConn([(7, "a.md", "A > B", "body", 0.25)])
    hits = pgstore.search(conn, [1.0, 0.0], 3)
    sql, params = conn.sql[0]
    assert "<=>" in sql and "LIMIT" in sql
    assert params[-1] == 3
    chunk, sim = hits[0]
    assert sim == 0.75
    assert chunk.doc_path == "a.md" and chunk.headings == ("A", "B") and chunk.text == "body"


def test_retriever_returns_results_ordered_by_similarity():
    conn = FakeConn([(1, "a.md", "", "x", 0.5), (2, "b.md", "", "y", 0.1)])
    index = PgIndex(conn, lambda texts: [[1.0, 0.0] for _ in texts])
    results = index.search("question", 5)
    assert all(isinstance(r, Result) for r in results)
    assert [r.chunk.doc_path for r in results] == ["b.md", "a.md"]
    assert results[0].score > results[1].score
    assert index.search("  ", 5) == []


def test_ask_pgvector_without_dsn_is_exit_2(capsys):
    code = main(["ask", "q", "--retriever", "pgvector"])
    assert code == 2
    assert "--dsn" in capsys.readouterr().err


def test_import_works_without_psycopg():
    code = (
        "import sys; sys.modules['psycopg'] = None; "
        "import docsearch, docsearch.cli, docsearch.pgstore, docsearch.pgretriever; "
        "print('psycopg' in sys.modules and sys.modules['psycopg'] is not None)"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "False"


def test_index_pg_builds_store_with_fake_connection(tmp_path):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    conn = FakeConn()
    import io

    out = io.StringIO()
    code = main(
        ["index-pg", "--dsn", "fake://", "--corpus", str(tmp_path)],
        out=out,
        embedder=lambda texts: [[1.0, 0.0, 0.0] for _ in texts],
        connect=lambda dsn: conn,
    )
    assert code == 0
    assert any("vector(3)" in s for s, _ in conn.sql)
    assert "Indexed 1" in out.getvalue()
