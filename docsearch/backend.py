import os
import shutil

from docsearch.ask import DEFAULT_MODEL
from docsearch.ollama import ollama_models

NO_BACKEND = (
    'No model backend found. Install Claude Code and run "claude login", '
    'or start Ollama and run "ollama pull qwen2.5:7b".'
)


class BackendError(ValueError):
    """No usable model backend; the message says what is missing and how to fix it."""


def _claude_model(model: str | None) -> str | None:
    value = model or os.environ.get("DOCSEARCH_MODEL") or DEFAULT_MODEL
    return None if value == "default" else value


def resolve_backend(
    backend: str,
    model: str | None,
    which=shutil.which,
    list_models=ollama_models,
) -> tuple[str, str | None]:
    """Return ("claude", model or None) or ("ollama", model); "auto" prefers claude."""
    if backend == "claude":
        return "claude", _claude_model(model)
    chosen = model or os.environ.get("DOCSEARCH_MODEL")
    if backend == "ollama":
        if not chosen:
            raise BackendError("--backend ollama needs a model: use --model NAME or DOCSEARCH_MODEL")
        return "ollama", chosen
    if backend != "auto":
        raise ValueError(backend)
    if which("claude"):
        return "claude", _claude_model(model)
    names = list_models()
    if chosen and names:
        return "ollama", chosen
    for name in names:
        if "embed" not in name:
            return "ollama", chosen or name
    raise BackendError(NO_BACKEND)
