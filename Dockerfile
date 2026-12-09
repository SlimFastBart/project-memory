FROM python:3.12-slim

RUN useradd --create-home --uid 1000 app
WORKDIR /app

# BM25 search only: the package is installed without its declared dependencies,
# then only the libraries the search-only server needs are added.
COPY pyproject.toml /app/pyproject.toml
COPY docsearch /app/docsearch
COPY corpus /app/corpus
RUN pip install --no-cache-dir --no-deps . \
    && pip install --no-cache-dir numpy fastapi uvicorn httpx pypdf \
    && mkdir -p /app/.cache \
    && chown -R app:app /app/.cache
RUN mkdir -p /data/uploads && chown app /data/uploads

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]

CMD ["python","-m","docsearch","serve","--corpora","fastapi,docker,ustawa,highway","--corpus-root","corpus","--retriever","bm25","--no-model","--host","0.0.0.0","--port","8000"]
