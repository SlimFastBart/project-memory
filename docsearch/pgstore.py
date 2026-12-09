"""PostgreSQL + pgvector store. The connection is passed in; psycopg is imported lazily."""

from typing import Sequence

from docsearch.chunking import Chunk

HEADING_SEP = " > "


def connect(dsn: str):
    try:
        import psycopg
    except ImportError:
        raise ValueError("install psycopg: uv pip install 'docsearch[postgres]'") from None
    return psycopg.connect(dsn)


def _literal(vec: Sequence[float]) -> str:
    return "[" + ",".join(repr(float(x)) for x in vec) + "]"


def create_schema(conn, dim: int) -> None:
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS chunks ("
        "id serial primary key, source text, heading text, text text, "
        f"embedding vector({int(dim)}))"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw "
        "ON chunks USING hnsw (embedding vector_cosine_ops)"
    )
    conn.commit()


def upsert_chunks(conn, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]) -> int:
    if len(chunks) != len(vectors):
        raise ValueError("chunks and vectors differ in length")
    for source in sorted({c.doc_path for c in chunks}):
        conn.execute("DELETE FROM chunks WHERE source = %s", (source,))
    for c, v in zip(chunks, vectors):
        conn.execute(
            "INSERT INTO chunks (source, heading, text, embedding) VALUES (%s, %s, %s, %s::vector)",
            (c.doc_path, HEADING_SEP.join(c.headings), c.text, _literal(v)),
        )
    conn.commit()
    return len(chunks)


def search(conn, query_vec: Sequence[float], k: int) -> list[tuple[Chunk, float]]:
    lit = _literal(query_vec)
    rows = conn.execute(
        "SELECT id, source, heading, text, embedding <=> %s::vector AS distance "
        "FROM chunks ORDER BY embedding <=> %s::vector LIMIT %s",
        (lit, lit, k),
    ).fetchall()
    out = []
    for id_, source, heading, text, distance in rows:
        headings = tuple(heading.split(HEADING_SEP)) if heading else ()
        out.append((Chunk(f"{source}#{id_}", source, "", headings, text), 1.0 - float(distance)))
    return out
