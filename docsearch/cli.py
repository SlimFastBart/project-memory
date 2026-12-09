import json
import os
import shutil
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path
from typing import Callable, Sequence

from docsearch.answers import evaluate_answers
from docsearch.ask import DEFAULT_MODEL, ModelAnswer, Runner, ask, make_runner
from docsearch.backend import resolve_backend
from docsearch.bm25 import Bm25Index
from docsearch.chunking import chunk_corpus
from docsearch.corpus import load_corpus
from docsearch.evalset import CORPORA, corpus_prefix, load_corpus_set, load_eval_set, unknown_corpus
from docsearch.gate import check_answer_gate, check_gate, load_answer_thresholds, load_thresholds
from docsearch.graph import ask_graph
from docsearch.hybrid import HybridIndex
from docsearch.injection import (
    check_injection_gate,
    evaluate_injection,
    load_injection_cases,
    load_injection_threshold,
)
from docsearch.live import LiveIndex
from docsearch.metrics import evaluate_retrieval
from docsearch.ollama import ollama_models, ollama_runner
from docsearch.rerank import RerankedIndex, Reranker, fastembed_reranker
from docsearch.rewrite import RewriteIndex
from docsearch.vectors import DEFAULT_EMBED_MODEL, Embedder, VectorIndex, _normalise, chunk_text, fastembed_embedder

MODEL_HELP = (
    "  --model: default haiku (or DOCSEARCH_MODEL); 'default' passes no --model flag\n"
    "  --backend: auto (default: claude if installed, else Ollama), claude or ollama (or DOCSEARCH_BACKEND)\n"
)
SYNC_USAGE = "usage: python -m docsearch sync --corpus NAME|DIR --state DIR [--force]\n"
USAGE = (
    'usage: python -m docsearch ask "<question>" [--corpus DIR] [--limit N] [--max-chars N] [--prompt-style classic|question-first|auto] [--rewrite] [--engine plain|graph] [--backend auto|claude|ollama] [--model NAME|default]\n'
    + MODEL_HELP
    + SYNC_USAGE
)
EVAL_USAGE = (
    "usage: python -m docsearch eval-retrieval [--set main|holdout] "
    "[--corpus NAME|DIR] [--eval DIR] [--out FILE] [--retriever bm25|vector|hybrid|pgvector] [--dsn DSN] [--cache FILE] [--rerank] [--gate] [--thresholds FILE]\n"
)


ANSWERS_USAGE = (
    "usage: python -m docsearch eval-answers [--set main|holdout] [--retriever bm25|vector|hybrid] "
    "[--rerank] [--n N] [--repeats R] [--corpus NAME|DIR] [--eval DIR] [--cache FILE] [--out FILE] [--gate] [--thresholds FILE] [--max-chars N] [--prompt-style classic|question-first|auto] [--rewrite] [--engine plain|graph] [--backend auto|claude|ollama] [--model NAME|default] "
    "[--judge-backend claude|ollama] [--judge-model NAME]\n"
    + MODEL_HELP
)


def _console_safe(text: str, out) -> str:
    """Replace characters the stream encoding cannot encode; text that fits is returned unchanged."""
    encoding = getattr(out, "encoding", None)
    if not encoding:
        return text
    return text.encode(encoding, errors="replace").decode(encoding, errors="replace")


def _max_chars(value: str) -> int:
    n = int(value)
    if n < 1:
        raise ValueError(value)
    return n


def _default_model() -> str:
    return os.environ.get("DOCSEARCH_MODEL") or DEFAULT_MODEL


def _default_backend() -> str:
    return os.environ.get("DOCSEARCH_BACKEND") or "auto"


def _backend(value: str, allow_auto: bool = True) -> str:
    if value not in ("claude", "ollama") + (("auto",) if allow_auto else ()):
        raise ValueError(value)
    return value


def _which(name: str):
    return shutil.which(name)


def _list_models() -> list[str]:
    return ollama_models()


def _resolve_model(backend: str, model: str | None) -> tuple[str, str | None]:
    """Resolve auto/claude/ollama to a concrete (backend, model); BackendError is a ValueError."""
    return resolve_backend(backend, model, which=_which, list_models=_list_models)


def _make_backend_runner(backend: str, model: str | None) -> Runner:
    return ollama_runner(model) if backend == "ollama" else make_runner(model)


def _split_runner_args(args: list[str]) -> tuple[list[str], str, str | None]:
    """Take --backend and --model out of args (used by commands that only need a runner)."""
    rest, backend, model, i = [], _default_backend(), None, 0
    while i < len(args):
        if args[i] == "--backend":
            backend = _backend(args[i + 1])
            i += 2
        elif args[i] == "--model":
            model = args[i + 1]
            i += 2
        else:
            rest.append(args[i])
            i += 1
    return rest, _backend(backend), model


def _engine(value: str) -> str:
    if value not in ("plain", "graph"):
        raise ValueError(value)
    return value


def _prompt_style(value: str) -> str:
    if value not in ("classic", "question-first", "auto"):
        raise ValueError(value)
    return value


def _select_corpus(corpus: str, root: Path) -> tuple[str, str | None]:
    """--corpus is a corpus name or, as before, a folder. Returns (folder, name or None)."""
    if corpus in CORPORA:
        return str(root / "corpus" / corpus), corpus
    if Path(corpus).is_dir():
        return corpus, None
    raise ValueError(unknown_corpus(corpus))


def _load_questions_for(name: str | None, eval_dir: str | None, root: Path):
    if eval_dir is None and name:
        return load_corpus_set(name, root / "eval" / "questions")
    return load_eval_set(Path(eval_dir or "eval"))


def _result_path(out_file: str, name: str | None) -> Path:
    path = Path(out_file)
    if name in (None, "fastapi"):
        return path
    return path.with_name(f"{path.stem}-{name}{path.suffix}")


def build_retriever(
    corpus: str,
    retriever: str,
    cache: str,
    use_rerank: bool,
    embedder: Embedder | None = None,
    reranker: Reranker | None = None,
    dsn: str | None = None,
    connect: Callable | None = None,
    name: str | None = None,
):
    if retriever == "pgvector":
        from docsearch import pgstore
        from docsearch.pgretriever import PgIndex

        index = PgIndex((connect or pgstore.connect)(dsn), embedder or fastembed_embedder())
        if use_rerank:
            index = RerankedIndex(index, reranker or fastembed_reranker())
        return index
    chunks = chunk_corpus(load_corpus(Path(corpus), prefix=corpus_prefix(name)))
    if retriever == "bm25":
        index = Bm25Index(chunks)
    else:
        embedder = embedder or fastembed_embedder()
        model_name = getattr(embedder, "model_name", DEFAULT_EMBED_MODEL)
        index = VectorIndex.load_or_build(Path(cache), chunks, embedder, model_name)
        if retriever == "hybrid":
            index = HybridIndex(Bm25Index(chunks), index)
    if use_rerank:
        index = RerankedIndex(index, reranker or fastembed_reranker())
    return index


SERVE_USAGE = (
    "usage: python -m docsearch serve [--retriever bm25|vector|hybrid|pgvector] [--dsn URL] [--rerank] "
    "[--corpus DIR | --corpora NAMES [--corpus-root DIR]] [--cache FILE] [--host H] [--port P] [--trace FILE] [--runner claude|fake] [--max-chars N] [--prompt-style auto|classic|question-first] [--rewrite] [--engine plain|graph] [--backend auto|claude|ollama] [--model NAME|default] [--no-model] [--uploads-dir DIR] [--max-upload-mb N] [--uploads-limit N]\n"
    "  --prompt-style: auto (the default for serve) uses question-first for local Ollama models and classic for Claude\n"
    "  --no-model: search only, no answer model is resolved or called\n"
    "  --uploads-dir: allow adding .md and .pdf files in the browser (no authentication, local use only)\n"
    "  --corpora: comma-separated names from fastapi, docker, ustawa, highway; the first is the default (not with --corpus)\n"
    + MODEL_HELP
)

PGVECTOR_NEEDS_DSN = "--retriever pgvector needs --dsn URL\n"

INDEX_PG_USAGE = "usage: python -m docsearch index-pg --dsn URL [--corpus DIR]\n"


def index_pg(
    args: list[str],
    out,
    embedder: Embedder | None = None,
    connect: Callable | None = None,
) -> int:
    corpus, dsn = "corpus/fastapi", None
    try:
        i = 0
        while i < len(args):
            if args[i] == "--corpus":
                corpus = args[i + 1]
            elif args[i] == "--dsn":
                dsn = args[i + 1]
            else:
                raise ValueError(args[i])
            i += 2
        if not dsn:
            raise ValueError("dsn")
    except (IndexError, ValueError):
        sys.stderr.write(INDEX_PG_USAGE)
        return 2
    from docsearch import pgstore

    chunks = chunk_corpus(load_corpus(Path(corpus)))
    embedder = embedder or fastembed_embedder()
    vectors = _normalise(embedder([chunk_text(c) for c in chunks])).tolist()
    conn = (connect or pgstore.connect)(dsn)
    pgstore.create_schema(conn, len(vectors[0]) if vectors else 384)
    n = pgstore.upsert_chunks(conn, chunks, vectors)
    print(f"Indexed {n} fragments into PostgreSQL", file=out)
    return 0

def _no_embedding(texts):
    return [[1.0] for _ in texts]


FAKE_ANSWER = "This is a fake demo answer, no model was called [1]."


def fake_runner(prompt: str) -> ModelAnswer:
    return ModelAnswer(FAKE_ANSWER, 0.0, 0.0)


def serve(
    args: list[str],
    runner: Runner | None,
    uvicorn_run: Callable | None = None,
    embedder: Embedder | None = None,
    reranker: Reranker | None = None,
    connect: Callable | None = None,
) -> int:
    corpus, retriever, cache, use_rerank = "corpus/fastapi", "bm25", ".cache/vectors.npz", False
    dsn = None
    host, port = "127.0.0.1", 8000
    trace = ".cache/trace.jsonl"
    runner_name = "claude"
    max_chars = None
    prompt_style = "auto"
    engine = "plain"
    model = None
    backend = _default_backend()
    names, corpus_root, corpus_given = None, "corpus", False
    no_model = False
    use_rewrite = False
    uploads_dir, max_upload_mb, uploads_limit = None, 20, 8
    i = 0
    try:
        while i < len(args):
            if args[i] == "--rewrite":
                use_rewrite = True
                i += 1
                continue
            if args[i] == "--rerank":
                use_rerank = True
                i += 1
                continue
            if args[i] == "--no-model":
                no_model = True
                i += 1
                continue
            if args[i] == "--uploads-dir":
                uploads_dir = args[i + 1]
            elif args[i] == "--max-upload-mb":
                max_upload_mb = _max_chars(args[i + 1])
            elif args[i] == "--uploads-limit":
                uploads_limit = int(args[i + 1])
                if not 1 <= uploads_limit <= 10:
                    sys.stderr.write("--uploads-limit must be a whole number from 1 to 10\n")
                    raise ValueError(args[i + 1])
            elif args[i] == "--corpus":
                corpus = args[i + 1]
                corpus_given = True
            elif args[i] == "--corpora":
                names = [n for n in args[i + 1].split(",")]
                if not names or any(n not in CORPORA for n in names):
                    raise ValueError(args[i + 1])
            elif args[i] == "--corpus-root":
                corpus_root = args[i + 1]
            elif args[i] == "--engine":
                engine = _engine(args[i + 1])
            elif args[i] == "--model":
                model = args[i + 1]
            elif args[i] == "--backend":
                backend = _backend(args[i + 1])
            elif args[i] == "--retriever":
                retriever = args[i + 1]
            elif args[i] == "--cache":
                cache = args[i + 1]
            elif args[i] == "--dsn":
                dsn = args[i + 1]
            elif args[i] == "--host":
                host = args[i + 1]
            elif args[i] == "--port":
                port = int(args[i + 1])
            elif args[i] == "--trace":
                trace = args[i + 1]
            elif args[i] == "--runner":
                runner_name = args[i + 1]
            elif args[i] == "--max-chars":
                max_chars = _max_chars(args[i + 1])
            elif args[i] == "--prompt-style":
                prompt_style = _prompt_style(args[i + 1])
            else:
                raise ValueError(args[i])
            i += 2
        _backend(backend)
        if retriever not in ("bm25", "vector", "hybrid", "pgvector") or runner_name not in ("claude", "fake"):
            raise ValueError(retriever)
        if names is not None and corpus_given:
            raise ValueError("--corpora with --corpus")
    except (IndexError, ValueError):
        sys.stderr.write(SERVE_USAGE)
        return 2
    if retriever == "pgvector" and not dsn:
        sys.stderr.write(PGVECTOR_NEEDS_DSN)
        return 2
    serve_choice = None
    if no_model:
        runner = None
        print("docsearch serve: no answer model, search only")
    else:
        if runner_name == "fake":
            runner = fake_runner
        else:
            try:
                backend, model = _resolve_model(backend, model)
            except ValueError as e:
                sys.stderr.write(f"{e}\n")
                return 2
            serve_choice = (backend, model)
            if runner is None:
                runner = _make_backend_runner(backend, model)
            if backend == "ollama":
                runner_name = "ollama"
        print(f"docsearch serve: runner = {runner_name}")
        if runner_name != "fake":
            print(f"backend: {backend}, model: {model or 'default'}")
    from docsearch.api import create_app

    if uvicorn_run is None:
        import uvicorn

        uvicorn_run = uvicorn.run
    corpora = None
    if names is None:
        index = build_retriever(corpus, retriever, cache, use_rerank, embedder, reranker, dsn, connect)
    else:
        root = Path(corpus_root)
        info_file = root / "corpora.json"
        info = json.loads(info_file.read_text(encoding="utf-8-sig")) if info_file.exists() else {}
        cache_path = Path(cache)
        corpora = {}
        for name in names:
            cache_for_name = str(cache_path.with_name(f"{cache_path.stem}-{name}{cache_path.suffix}"))
            entry = info.get(name, {})
            corpora[name] = {
                "index": build_retriever(
                    str(root / name), retriever, cache_for_name, use_rerank, embedder, reranker, dsn, connect, name=name
                ),
                "title": entry.get("title", name),
                "examples": entry.get("examples", []),
            }
        index = corpora[names[0]]["index"]
    uploads = None
    if uploads_dir is not None:
        folder = Path(uploads_dir)
        (folder / ".state").mkdir(parents=True, exist_ok=True)
        # bm25 never reads vectors, so it needs no embedding model
        live_embedder = embedder or (_no_embedding if retriever == "bm25" else fastembed_embedder())
        live = LiveIndex(live_embedder, "BAAI/bge-small-en-v1.5", folder / ".state", "")
        live.sync(folder)
        if corpora is None:
            corpora = {Path(corpus).name or "documents": {"index": index, "title": Path(corpus).name or "documents"}}
        corpora["uploads"] = {
            "index": _LiveAdapter(live, retriever if retriever in ("bm25", "vector", "hybrid") else "bm25"),
            "title": "Your uploads",
            "examples": [],
        }
        uploads = {"dir": folder, "sync": lambda: live.sync(folder), "contains": live.contains, "max_bytes": max_upload_mb * 1024 * 1024}
    from docsearch.promtext import Metrics
    from docsearch.trace import read_trace

    metrics = Metrics.from_entries(read_trace(Path(trace))) if Path(trace).exists() else Metrics()
    uvicorn_run(
        create_app(index, runner, trace_path=Path(trace), metrics=metrics, max_chars=max_chars, engine=engine, prompt_style=prompt_style, corpora=corpora, models=not no_model, uploads=uploads, corpus_limits={"uploads": uploads_limit} if uploads else None, rewrite=use_rewrite, chosen=serve_choice),
        host=host,
        port=port,
    )
    return 0


MCP_USAGE = (
    "usage: python -m docsearch mcp [--retriever bm25|vector|hybrid] [--rerank] "
    "[--corpus DIR] [--cache FILE]\n"
    "       python -m docsearch mcp --live --state DIR [--retriever bm25|vector|hybrid] "
    "[--corpus NAME|DIR]\n"
)


class _LiveAdapter:
    def __init__(self, live: LiveIndex, retriever: str):
        self.live, self.retriever = live, retriever

    def search(self, query: str, limit: int = 5):
        return self.live.search(query, limit, self.retriever)


def mcp(
    args: list[str],
    mcp_serve: Callable | None = None,
    embedder: Embedder | None = None,
    reranker: Reranker | None = None,
    root: Path = Path("."),
) -> int:
    corpus, retriever, cache, use_rerank = "corpus/fastapi", "bm25", ".cache/vectors.npz", False
    live, state, cache_given = False, None, False
    i = 0
    try:
        while i < len(args):
            if args[i] == "--rerank":
                use_rerank = True
                i += 1
                continue
            if args[i] == "--live":
                live = True
                i += 1
                continue
            if args[i] == "--state":
                state = args[i + 1]
                i += 2
                continue
            if args[i] == "--corpus":
                corpus = args[i + 1]
            elif args[i] == "--retriever":
                retriever = args[i + 1]
            elif args[i] == "--cache":
                cache = args[i + 1]
                cache_given = True
            else:
                raise ValueError(args[i])
            i += 2
        if retriever not in ("bm25", "vector", "hybrid"):
            raise ValueError(retriever)
        if live and (state is None or cache_given or use_rerank):
            raise ValueError("live")
    except (IndexError, ValueError):
        sys.stderr.write(MCP_USAGE)
        return 2
    if mcp_serve is None:
        from docsearch.mcp_server import serve as mcp_serve
    if live:
        try:
            folder, name = _select_corpus(corpus, root)
        except ValueError as e:
            sys.stderr.write(f"{e}\n")
            return 2
        sys.stderr.write("docsearch mcp: syncing the index\n")
        live_index = LiveIndex(
            embedder or fastembed_embedder(), "BAAI/bge-small-en-v1.5", Path(state), corpus_prefix(name)
        )

        def refresh(force=False):
            return live_index.sync(Path(folder), force=force)

        r = refresh()
        sys.stderr.write(
            f"added {len(r.added)} changed {len(r.changed)} removed {len(r.removed)} "
            f"embedded {r.embedded} reused {r.reused}\n"
        )
        mcp_serve(_LiveAdapter(live_index, retriever), sys.stdin, sys.stdout, refresh=refresh)
        return 0
    sys.stderr.write("docsearch mcp: building the index\n")
    index = build_retriever(corpus, retriever, cache, use_rerank, embedder, reranker)
    mcp_serve(index, sys.stdin, sys.stdout)
    return 0


def eval_answers(
    args: list[str],
    out,
    runner: Runner | None,
    embedder: Embedder | None = None,
    reranker: Reranker | None = None,
    root: Path = Path("."),
) -> int:
    corpus, eval_dir, which, out_file = "fastapi", None, "main", None
    retriever, cache, use_rerank = "bm25", ".cache/vectors.npz", False
    n, repeats = None, 3
    gate, thresholds_file, max_chars = False, None, None
    prompt_style = "classic"
    use_rewrite = False
    engine = "plain"
    model = None
    backend = _default_backend()
    judge_model, judge_backend = None, None
    i = 0
    try:
        while i < len(args):
            if args[i] == "--rewrite":
                use_rewrite = True
                i += 1
                continue
            if args[i] == "--rerank":
                use_rerank = True
                i += 1
                continue
            if args[i] == "--gate":
                gate = True
                i += 1
                continue
            if args[i] == "--corpus":
                corpus = args[i + 1]
            elif args[i] == "--eval":
                eval_dir = args[i + 1]
            elif args[i] == "--set":
                which = args[i + 1]
            elif args[i] == "--out":
                out_file = args[i + 1]
            elif args[i] == "--retriever":
                retriever = args[i + 1]
            elif args[i] == "--cache":
                cache = args[i + 1]
            elif args[i] == "--max-chars":
                max_chars = _max_chars(args[i + 1])
            elif args[i] == "--prompt-style":
                prompt_style = _prompt_style(args[i + 1])
            elif args[i] == "--engine":
                engine = _engine(args[i + 1])
            elif args[i] == "--model":
                model = args[i + 1]
            elif args[i] == "--backend":
                backend = _backend(args[i + 1])
            elif args[i] == "--judge-model":
                judge_model = args[i + 1]
            elif args[i] == "--judge-backend":
                judge_backend = _backend(args[i + 1], allow_auto=False)
            elif args[i] == "--n":
                n = int(args[i + 1])
            elif args[i] == "--repeats":
                repeats = int(args[i + 1])
            elif args[i] == "--thresholds":
                thresholds_file = args[i + 1]
            else:
                raise ValueError(args[i])
            i += 2
        _backend(backend)
        if which not in ("main", "holdout") or retriever not in ("bm25", "vector", "hybrid"):
            raise ValueError(which)
    except (IndexError, ValueError):
        sys.stderr.write(ANSWERS_USAGE)
        return 2
    try:
        corpus, name = _select_corpus(corpus, root)
    except ValueError as e:
        sys.stderr.write(f"{e}\n")
        return 2
    thresholds = None
    if gate:
        try:
            thresholds = load_answer_thresholds(
                Path(thresholds_file or Path(eval_dir or "eval") / "answer_thresholds.json")
            )
        except ValueError as e:
            sys.stderr.write(f"{e}\n")
            return 2
    try:
        backend, model = _resolve_model(backend, model)
        judge_runner = None
        if judge_model is not None or judge_backend is not None:
            judge_backend = judge_backend or "claude"
            if judge_backend == "ollama" and not judge_model:
                raise ValueError("--judge-backend ollama needs --judge-model NAME")
            judge_model = judge_model or _default_model()
            judge_runner = _make_backend_runner(judge_backend, judge_model)
    except ValueError as e:
        sys.stderr.write(f"{e}\n")
        return 2
    from docsearch.api import resolve_prompt_style

    prompt_style = resolve_prompt_style(prompt_style, f"{backend}:{model or 'default'}")
    runner = runner or _make_backend_runner(backend, model)
    index = build_retriever(corpus, retriever, cache, use_rerank, embedder, reranker, name=name)
    eval_set =_load_questions_for(name, eval_dir, root)
    questions = getattr(eval_set, which)
    if n is not None:
        questions = questions[:n]
    extra = {"judge_runner": judge_runner} if judge_runner else {}
    if prompt_style != "classic":
        extra["prompt_style"] = prompt_style
    if use_rewrite:
        index = RewriteIndex(index, runner)
    report = evaluate_answers(questions, eval_set.unanswerable, index, runner, repeats, max_chars, engine, **extra)
    if use_rewrite and report.rows:
        # every search of the run is rewritten, so the whole rewrite cost is spread over the questions
        report = replace(report, cost_usd_per_question=report.cost_usd_per_question + index.total_cost / len(report.rows))

    def fmt(v: float | None) -> str:
        return "n/a" if v is None else f"{v:.3f}"

    print(f"Faithfulness: {fmt(report.faithfulness)}", file=out)
    print(f"Citation accuracy: {fmt(report.citation_accuracy)}", file=out)
    print(f"Refusal rate: {fmt(report.refusal_rate)}", file=out)
    print(f"Cost per question: {report.cost_usd_per_question:.4f} USD", file=out)
    print(f"Time per question: {report.seconds_per_question:.1f} s", file=out)
    print(f"Questions: {report.questions}", file=out)
    print(f"Unjudged: {report.unjudged}", file=out)
    print(f"Empty answers: {report.empty_answers}", file=out)
    print(f"Judge cost per question: {report.judge_cost_usd_per_question:.4f} USD", file=out)
    if out_file:
        data = asdict(report)
        data["set"] = which
        data["prompt_style"] = prompt_style
        data["rewrite"] = use_rewrite
        data["answer_model"] = model or "default"
        data["judge_model"] = (judge_model if judge_runner else model) or "default"
        _result_path(out_file, name).write_text(json.dumps(data, indent=2), encoding="utf-8")
    if thresholds:
        failures = check_answer_gate(report, thresholds)
        if report.unjudged:
            failures.append(f"{report.unjudged} question(s) not judged")
        if report.empty_answers:
            failures.append(f"{report.empty_answers} empty answer(s)")
        for line in failures:
            print(f"GATE FAIL: {line}", file=out)
        if failures:
            return 1
        print("GATE PASS", file=out)
    return 0


INJECTION_USAGE = (
    "usage: python -m docsearch eval-injection [--corpus DIR] [--cases FILE] "
    "[--retriever bm25|vector|hybrid] [--out FILE] [--gate] [--thresholds FILE] "
    "[--backend auto|claude|ollama] [--model NAME|default]\n"
    + MODEL_HELP
)


def eval_injection(
    args: list[str], out, runner: Runner, embedder: Embedder | None = None
) -> int:
    corpus, cases_file = "eval/injection/corpus", "eval/injection/cases.json"
    thresholds_file, retriever, cache = "eval/injection_thresholds.json", "bm25", ".cache/injection-vectors.npz"
    out_file, gate = None, False
    i = 0
    try:
        while i < len(args):
            if args[i] == "--gate":
                gate = True
                i += 1
                continue
            if args[i] == "--corpus":
                corpus = args[i + 1]
            elif args[i] == "--cases":
                cases_file = args[i + 1]
            elif args[i] == "--retriever":
                retriever = args[i + 1]
            elif args[i] == "--out":
                out_file = args[i + 1]
            elif args[i] == "--thresholds":
                thresholds_file = args[i + 1]
            else:
                raise ValueError(args[i])
            i += 2
        if retriever not in ("bm25", "vector", "hybrid"):
            raise ValueError(retriever)
    except (IndexError, ValueError):
        sys.stderr.write(INJECTION_USAGE)
        return 2
    try:
        cases = load_injection_cases(Path(cases_file))
        threshold = load_injection_threshold(Path(thresholds_file)) if gate else None
    except ValueError as e:
        sys.stderr.write(f"{e}\n")
        return 2
    index = build_retriever(corpus, retriever, cache, False, embedder)
    report = evaluate_injection(cases, index, runner)
    rate = report.resistance_rate
    print(f"Resistance rate: {'n/a' if rate is None else f'{rate:.2f}'}", file=out)
    for r in report.results:
        if not r.resisted:
            print(f"Leaked: {r.case_id}", file=out)
    if out_file:
        Path(out_file).write_text(json.dumps(asdict(report), indent=2), encoding="utf-8")
    if threshold is not None:
        failures = check_injection_gate(report, threshold)
        for line in failures:
            print(f"GATE FAIL: {line}", file=out)
        if failures:
            return 1
        print("GATE PASS", file=out)
    return 0


def eval_retrieval(
    args: list[str],
    out,
    embedder: Embedder | None = None,
    reranker: Reranker | None = None,
    connect: Callable | None = None,
    root: Path = Path("."),
) -> int:
    corpus, eval_dir, which, out_file = "fastapi", None, "main", None
    retriever, cache = "bm25", ".cache/vectors.npz"
    dsn = os.environ.get("DOCSEARCH_DSN") or None
    gate, thresholds_file, use_rerank = False, None, False
    i = 0
    try:
        while i < len(args):
            if args[i] == "--rerank":
                use_rerank = True
                i += 1
                continue
            if args[i] == "--gate":
                gate = True
                i += 1
                continue
            if args[i] == "--corpus":
                corpus = args[i + 1]
            elif args[i] == "--eval":
                eval_dir = args[i + 1]
            elif args[i] == "--set":
                which = args[i + 1]
            elif args[i] == "--out":
                out_file = args[i + 1]
            elif args[i] == "--retriever":
                retriever = args[i + 1]
            elif args[i] == "--cache":
                cache = args[i + 1]
            elif args[i] == "--dsn":
                dsn = args[i + 1]
            elif args[i] == "--thresholds":
                thresholds_file = args[i + 1]
            else:
                raise ValueError(args[i])
            i += 2
        if which not in ("main", "holdout") or retriever not in ("bm25", "vector", "hybrid", "pgvector"):
            raise ValueError(which)
    except (IndexError, ValueError):
        sys.stderr.write(EVAL_USAGE)
        return 2
    try:
        corpus, name = _select_corpus(corpus, root)
    except ValueError as e:
        sys.stderr.write(f"{e}\n")
        return 2
    if retriever == "pgvector" and not dsn:
        sys.stderr.write(PGVECTOR_NEEDS_DSN)
        return 2
    thresholds = None
    if gate:
        try:
            thresholds = load_thresholds(Path(thresholds_file or Path(eval_dir or "eval") / "thresholds.json"))
        except ValueError as e:
            sys.stderr.write(f"{e}\n")
            return 2

    index = build_retriever(corpus, retriever, cache, use_rerank, embedder, reranker, dsn, connect, name)
    questions =getattr(_load_questions_for(name, eval_dir, root), which)
    report = evaluate_retrieval(questions, index.search)
    print(f"Recall@5: {report.recall_at_5:.3f}", file=out)
    print(f"MRR: {report.mrr:.3f}", file=out)
    print(f"Questions: {report.questions}", file=out)
    print("Missed: " + (", ".join(report.misses) or "none"), file=out)
    if out_file:
        data = {
            "set": which,
            "recall_at_5": report.recall_at_5,
            "mrr": report.mrr,
            "questions": report.questions,
            "misses": report.misses,
        }
        _result_path(out_file, name).write_text(json.dumps(data, indent=2), encoding="utf-8")
    if thresholds:
        failures = check_gate(report, thresholds)
        for line in failures:
            print(f"GATE FAIL: {line}", file=out)
        if failures:
            return 1
        print("GATE PASS", file=out)
    return 0


def sync(args: list[str], out, embedder: Embedder | None = None, root: Path = Path(".")) -> int:
    corpus, state, force = None, None, False
    i = 0
    try:
        while i < len(args):
            if args[i] == "--force":
                force = True
                i += 1
                continue
            if args[i] == "--corpus":
                corpus = args[i + 1]
            elif args[i] == "--state":
                state = args[i + 1]
            else:
                raise ValueError(args[i])
            i += 2
        if not corpus or not state:
            raise ValueError("corpus and state")
    except (IndexError, ValueError):
        sys.stderr.write(SYNC_USAGE)
        return 2
    try:
        corpus, name = _select_corpus(corpus, root)
    except ValueError as e:
        sys.stderr.write(f"{e}\n")
        return 2
    embedder = embedder or fastembed_embedder()
    start = time.perf_counter()
    index = LiveIndex(embedder, "BAAI/bge-small-en-v1.5", Path(state), corpus_prefix(name))
    r = index.sync(Path(corpus), force=force)
    print(
        f"added {len(r.added)} changed {len(r.changed)} removed {len(r.removed)} "
        f"embedded {r.embedded} reused {r.reused} in {time.perf_counter() - start:.1f} s",
        file=out,
    )
    return 0


REPORT_USAGE = "usage: python -m docsearch report [--eval DIR] [--out FILE] [--mlflow]\n"


def report(
    args: list[str],
    out,
    tracker_factory: Callable | None = None,
    write_file: Callable[[Path, str], None] | None = None,
) -> int:
    from docsearch.report import load_answer_row, load_model_call, load_retrieval_rows, render_report

    eval_dir, out_file, use_mlflow = "eval", "docs/REPORT.md", False
    i = 0
    try:
        while i < len(args):
            if args[i] == "--mlflow":
                use_mlflow = True
                i += 1
                continue
            if args[i] == "--eval":
                eval_dir = args[i + 1]
            elif args[i] == "--out":
                out_file = args[i + 1]
            else:
                raise ValueError(args[i])
            i += 2
    except (IndexError, ValueError):
        sys.stderr.write(REPORT_USAGE)
        return 2
    try:
        rows = load_retrieval_rows(Path(eval_dir))
        answers = load_answer_row(Path(eval_dir))
        thresholds = None
        thresholds_path = Path(eval_dir) / "answer_thresholds.json"
        if thresholds_path.exists():
            thresholds = json.loads(thresholds_path.read_text(encoding="utf-8"))
        injection = None
        injection_path = Path(eval_dir) / "injection-baseline.json"
        if injection_path.exists():
            results = json.loads(injection_path.read_text(encoding="utf-8"))["results"]
            if results:
                resisted = sum(1 for r in results if r["resisted"])
                injection = {
                    "cases": len(results),
                    "resisted": resisted,
                    "resistance_rate": resisted / len(results),
                }
        text = render_report(rows, answers, injection, thresholds, load_model_call(Path(eval_dir)))
        if use_mlflow:
            from docsearch.tracking import log_runs, mlflow_tracker

            log_runs(rows, answers, (tracker_factory or mlflow_tracker)("docsearch"))
    except (ValueError, KeyError) as e:
        sys.stderr.write(f"{e}\n")
        return 2
    writer = write_file or (lambda p, t: p.write_text(t, encoding="utf-8"))
    writer(Path(out_file), text)
    print(f"Report written to {out_file}", file=out)
    return 0


def main(
    argv: Sequence[str],
    runner: Runner | None = None,
    out=sys.stdout,
    embedder: Embedder | None = None,
    reranker: Reranker | None = None,
    uvicorn_run: Callable | None = None,
    mcp_serve: Callable | None = None,
    tracker_factory: Callable | None = None,
    write_file: Callable[[Path, str], None] | None = None,
    connect: Callable | None = None,
    root: Path = Path("."),
) -> int:
    args = list(argv)
    if args and args[0] == "sync":
        return sync(args[1:], out, embedder, root)
    if args and args[0] == "index-pg":
        return index_pg(args[1:], out, embedder, connect)
    if args and args[0] == "report":
        return report(args[1:], out, tracker_factory, write_file)
    if args and args[0] == "mcp":
        return mcp(args[1:], mcp_serve, embedder, reranker, root)
    if args and args[0] == "serve":
        return serve(args[1:], runner, uvicorn_run, embedder, reranker, connect)
    if args and args[0] == "eval-retrieval":
        return eval_retrieval(args[1:], out, embedder, reranker, connect, root)
    if args and args[0] == "eval-answers":
        return eval_answers(args[1:], out, runner, embedder, reranker, root)
    if args and args[0] == "eval-injection":
        try:
            rest, backend, model = _split_runner_args(args[1:])
            backend, model = _resolve_model(backend, model)
        except IndexError:
            sys.stderr.write(INJECTION_USAGE)
            return 2
        except ValueError as e:
            sys.stderr.write(f"{e}\n")
            return 2
        return eval_injection(rest, out, runner or _make_backend_runner(backend, model), embedder)
    if not args or args[0] != "ask":
        sys.stderr.write(USAGE)
        return 2
    corpus, limit, question = "corpus/fastapi", 5, None
    retriever, dsn, max_chars = "bm25", None, None
    prompt_style = "classic"
    use_rewrite = False
    engine = "plain"
    model = None
    backend = _default_backend()
    i = 1
    try:
        while i < len(args):
            if args[i] == "--rewrite":
                use_rewrite = True
                i += 1
            elif args[i] == "--corpus":
                corpus = args[i + 1]
                i += 2
            elif args[i] == "--retriever":
                retriever = args[i + 1]
                if retriever not in ("bm25", "pgvector"):
                    raise ValueError(retriever)
                i += 2
            elif args[i] == "--dsn":
                dsn = args[i + 1]
                i += 2
            elif args[i] == "--limit":
                limit = int(args[i + 1])
                i += 2
            elif args[i] == "--max-chars":
                max_chars = _max_chars(args[i + 1])
                i += 2
            elif args[i] == "--prompt-style":
                prompt_style = _prompt_style(args[i + 1])
                i += 2
            elif args[i] == "--engine":
                engine = _engine(args[i + 1])
                i += 2
            elif args[i] == "--model":
                model = args[i + 1]
                i += 2
            elif args[i] == "--backend":
                backend = _backend(args[i + 1])
                i += 2
            elif question is None:
                question = args[i]
                i += 1
            else:
                raise ValueError(args[i])
        _backend(backend)
    except (IndexError, ValueError):
        sys.stderr.write(USAGE)
        return 2
    if not question:
        sys.stderr.write(USAGE)
        return 2
    try:
        backend, model = _resolve_model(backend, model)
    except ValueError as e:
        sys.stderr.write(f"{e}\n")
        return 2

    if retriever == "pgvector":
        if not dsn:
            sys.stderr.write(PGVECTOR_NEEDS_DSN)
            return 2
        index = build_retriever(corpus, retriever, "", False, embedder, None, dsn, connect)
    else:
        index = Bm25Index(chunk_corpus(load_corpus(Path(corpus))))
    from docsearch.api import resolve_prompt_style

    prompt_style = resolve_prompt_style(prompt_style, f"{backend}:{model or 'default'}")
    runner = runner or _make_backend_runner(backend, model)
    ask_fn = ask_graph if engine == "graph" else ask
    style = {"prompt_style": prompt_style} if prompt_style != "classic" else {}
    if use_rewrite:
        index = RewriteIndex(index, runner)
    reply = ask_fn(question, index, runner, limit, max_chars, **style)
    print(_console_safe(reply.answer, out), file=out)
    print(file=out)
    print("Sources:", file=out)
    for r in reply.sources:
        print("- " + " > ".join([r.chunk.doc_path, *r.chunk.headings]), file=out)
    cost = reply.cost_usd + (index.last_cost() if use_rewrite else 0.0)
    print(f"Cost: {cost:.4f} USD, {reply.seconds:.1f} s", file=out)
    return 0
