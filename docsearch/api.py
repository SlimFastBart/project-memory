import re
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator

from docsearch.ask import Runner, ask, make_runner
from docsearch.backend import resolve_backend
from docsearch.excerpt import best_excerpt, query_terms
from docsearch.graph import ask_graph
from docsearch.ollama import ollama_models, ollama_runner
from docsearch.promtext import Metrics
from docsearch.render import parse_answer
from docsearch.rewrite import RewriteIndex
from docsearch.retrieval import Retriever
from docsearch.trace import TraceEntry, append_trace

PAGE = Path(__file__).parent / "static" / "index.html"
UPLOAD_NAME = re.compile(r"[A-Za-z0-9._ -]{1,100}")
UPLOAD_EXTENSIONS = (".md", ".pdf")
DEFAULT_MAX_UPLOAD_BYTES = 20 * 1024 * 1024


def _page_of(headings) -> int | None:
    """The N of the last heading of the form "Page N", or None."""
    for h in reversed(headings):
        m = re.fullmatch(r"Page (\d+)", h)
        if m:
            return int(m.group(1))
    return None


def _excerpt_keys(text: str, query: str) -> dict:
    excerpt, start = best_excerpt(text, query)
    return {"excerpt": excerpt, "excerpt_start": start}


class AskRequest(BaseModel):
    question: str
    limit: int | None = Field(default=None, ge=1, le=10)
    model: str | None = None
    corpus: str | None = None
    rewrite: bool | None = None

    @field_validator("question")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("question must not be empty")
        return v


def resolve_prompt_style(style: str, model_id: str) -> str:
    """"auto" becomes question-first for local Ollama models and classic for everything else."""
    if style == "auto":
        return "question-first" if model_id.startswith("ollama:") else "classic"
    if style in ("classic", "question-first"):
        return style
    raise ValueError(style)


def _default_factory(model_id: str) -> Runner:
    kind, name = model_id.split(":", 1)
    return ollama_runner(name) if kind == "ollama" else make_runner(None if name == "default" else name)


def create_app(
    index: Retriever,
    runner: Runner,
    limit: int = 5,
    trace_path: Path | None = None,
    metrics: Metrics | None = None,
    max_chars: int | None = None,
    engine: str = "plain",
    prompt_style: str = "classic",
    which=shutil.which,
    list_models=ollama_models,
    runner_factory=_default_factory,
    corpora: dict[str, dict] | None = None,
    models: bool = True,
    uploads: dict | None = None,
    corpus_limits: dict[str, int] | None = None,
    rewrite: bool = False,
    chosen: tuple[str, str | None] | None = None,
) -> FastAPI:
    resolve_prompt_style(prompt_style, "")
    app = FastAPI(title="docsearch")
    metrics = metrics if metrics is not None else Metrics()
    runners: dict[str, Runner] = {}

    def backends() -> tuple[list[dict], str | None]:
        """Options that work on this machine and the id auto-selection picks; never raises."""
        if not models:
            return [], None
        try:
            options = []
            if which("claude"):
                options.append({"id": "claude:haiku", "label": "Claude Haiku"})
                options.append({"id": "claude:default", "label": "Claude (account default)"})
            for name in list_models():
                if "embed" not in name:
                    options.append({"id": f"ollama:{name}", "label": f"{name} (local)"})
            if not options:
                return [], None
            kind, name = chosen or resolve_backend("auto", None, which=which, list_models=list_models)
            default_id = f"{kind}:{name or 'default'}"
            if chosen and default_id not in [o["id"] for o in options]:
                label = f"{name} (local)" if kind == "ollama" else name or "Claude (account default)"
                options.append({"id": default_id, "label": label})
        except Exception:
            return [], None
        ids = [o["id"] for o in options]
        return options, default_id if default_id in ids else ids[0]

    def log(question: str, sources: int, refused: bool, error: bool, cost: float, seconds: float, model=None):
        entry = TraceEntry(
            datetime.now(timezone.utc).isoformat(), len(question), sources, refused, error, cost, seconds, model
        )
        metrics.record(entry)
        if trace_path is not None:
            append_trace(trace_path, entry)

    @app.get("/metrics")
    def metrics_endpoint() -> Response:
        return Response(metrics.render(), headers={"content-type": "text/plain; version=0.0.4"})

    @app.get("/", response_class=HTMLResponse)
    def page() -> str:
        return PAGE.read_text(encoding="utf-8")

    @app.get("/backends")
    def backends_endpoint() -> dict:
        options, default = backends()
        return {"options": options, "default": default}

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    def pick(name: str | None):
        """(corpus name or None, index); index is None for an unknown corpus."""
        if not corpora:
            return None, index
        name = name if name is not None else next(iter(corpora))
        if name not in corpora:
            return name, None
        return name, corpora[name]["index"]

    @app.get("/corpora")
    def corpora_endpoint() -> dict:
        if not corpora:
            return {"corpora": [], "default": None}
        return {
            "corpora": [
                {"name": n, "title": c.get("title", n), "examples": list(c.get("examples", []))}
                for n, c in corpora.items()
            ],
            "default": next(iter(corpora)),
        }

    @app.get("/search")
    def search_endpoint(q: str, corpus: str | None = None, limit: int | None = Query(None, ge=1, le=10)):
        if not q.strip():
            return JSONResponse({"error": "query must not be empty"}, status_code=400)
        name, use_index = pick(corpus)
        if use_index is None:
            return JSONResponse({"error": "unknown corpus"}, status_code=400)
        limit = limit or (corpus_limits or {}).get(name) or 5
        return {
            "corpus": name,
            "query": q,
            "terms": query_terms(q),
            "results": [
                {
                    "path": r.chunk.doc_path,
                    "heading": " > ".join(r.chunk.headings),
                    "page": _page_of(r.chunk.headings),
                    "text": r.chunk.text,
                    **_excerpt_keys(r.chunk.text, q),
                    "score": r.score,
                }
                for r in use_index.search(q, limit)
            ],
        }

    max_bytes = uploads.get("max_bytes", DEFAULT_MAX_UPLOAD_BYTES) if uploads else 0

    def checked_path(name: str | None):
        """(name, path) for a valid upload name, or (None, error response)."""
        clean = re.split(r"[\\/]", name or "")[-1]
        if not UPLOAD_NAME.fullmatch(clean) or not clean.lower().endswith(UPLOAD_EXTENSIONS):
            return None, JSONResponse({"error": "unsupported file name"}, status_code=400)
        root = Path(uploads["dir"]).resolve()
        path = (root / clean).resolve()
        if path.parent != root:
            return None, JSONResponse({"error": "unsupported file name"}, status_code=400)
        return clean, path

    @app.get("/upload-info")
    def upload_info() -> dict:
        if not uploads:
            return {"enabled": False}
        return {"enabled": True, "max_mb": max_bytes // (1024 * 1024), "extensions": list(UPLOAD_EXTENSIONS)}

    @app.get("/uploads")
    def uploads_list():
        if not uploads:
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        root = Path(uploads["dir"])
        files = [p.name for p in root.iterdir() if p.is_file()] if root.is_dir() else []
        return {"files": sorted(f for f in files if f.lower().endswith(UPLOAD_EXTENSIONS))}

    @app.post("/upload")
    async def upload_endpoint(request: Request, name: str | None = None):
        if not uploads:
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        clean, path = checked_path(name)
        if clean is None:
            return path
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > max_bytes:
            return JSONResponse({"error": "file too large"}, status_code=413)
        body = b""
        async for part in request.stream():
            body += part
            if len(body) > max_bytes:
                return JSONResponse({"error": "file too large"}, status_code=413)
        if not body:
            return JSONResponse({"error": "empty file"}, status_code=400)
        if clean.lower().endswith(".pdf"):
            if not body.startswith(b"%PDF-"):
                return JSONResponse({"error": "not a pdf"}, status_code=400)
        else:
            try:
                body.decode("utf-8")
            except UnicodeDecodeError:
                return JSONResponse({"error": "not utf-8"}, status_code=400)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        report = uploads["sync"]()
        answer = {
            "ok": True,
            "name": clean,
            "added": len(report.added),
            "changed": len(report.changed),
            "removed": len(report.removed),
        }
        contains = uploads.get("contains")
        if contains is not None:
            answer["indexed"] = bool(contains(clean))
            if not answer["indexed"]:
                answer["warning"] = "no searchable text was found in this file"
        return answer

    @app.delete("/upload")
    async def upload_delete(name: str | None = None):
        if not uploads:
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        clean, path = checked_path(name)
        if clean is None:
            return path
        if not path.is_file():
            return JSONResponse({"error": "not found"}, status_code=404)
        path.unlink()
        report = uploads["sync"]()
        return {"ok": True, "removed": len(report.removed)}

    @app.post("/ask")
    def ask_endpoint(req: AskRequest):
        if not models:
            return JSONResponse({"error": "no answer model is available"}, status_code=503)
        started = time.monotonic()
        corpus_name, chosen = pick(req.corpus)
        if chosen is None:
            return JSONResponse({"error": "unknown corpus"}, status_code=400)
        options, default = backends()
        model_id = req.model if req.model is not None else default
        if req.model is not None and req.model not in [o["id"] for o in options]:
            return JSONResponse({"error": "unknown model"}, status_code=400)
        if model_id is None:
            use = runner
        else:
            if model_id not in runners:
                runners[model_id] = runner if model_id == default else runner_factory(model_id)
            use = runners[model_id]
        use_rewrite = rewrite if req.rewrite is None else req.rewrite
        if use_rewrite:
            chosen = RewriteIndex(chosen, use)
        try:
            ask_fn = ask_graph if engine == "graph" else ask
            resolved = resolve_prompt_style(prompt_style, model_id or "")
            style = {"prompt_style": resolved} if resolved != "classic" else {}
            reply = ask_fn(req.question, chosen, use, req.limit or (corpus_limits or {}).get(corpus_name) or limit, max_chars, **style)
        except Exception:
            log(req.question, 0, False, True, 0.0, time.monotonic() - started, model_id)
            return JSONResponse({"detail": "model call failed"}, status_code=502)
        refused = reply.refused
        cost = reply.cost_usd + (chosen.last_cost() if use_rewrite else 0.0)
        log(req.question, len(reply.sources), refused, False, cost, reply.seconds, model_id)
        extra = {"rewrite": chosen.last_rewrite()} if use_rewrite else {}
        return {
            "answer": reply.answer,
            "answer_blocks": [] if refused else parse_answer(reply.answer),
            "refused": refused,
            "terms": query_terms(req.question),
            "sources": [
                {
                    "path": r.chunk.doc_path,
                    "heading": " > ".join(r.chunk.headings),
                    "page": _page_of(r.chunk.headings),
                    "text": r.chunk.text,
                    **_excerpt_keys(r.chunk.text, req.question),
                }
                for r in reply.sources
            ],
            "cost_usd": cost,
            "seconds": reply.seconds,
            "model": model_id,
            **extra,
        }

    return app
