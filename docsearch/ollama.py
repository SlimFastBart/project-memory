import json
import os
import time
import urllib.request

from docsearch.ask import ModelAnswer, Runner

DEFAULT_HOST = "http://localhost:11434"


def resolve_host(host: str | None = None) -> str:
    value = (host or os.environ.get("OLLAMA_HOST") or DEFAULT_HOST).strip().rstrip("/")
    return value if "://" in value else "http://" + value


def ollama_models(host: str | None = None, timeout: float = 2.0) -> list[str]:
    """Names of the models the Ollama server has; empty when it cannot be reached."""
    try:
        with urllib.request.urlopen(resolve_host(host) + "/api/tags", timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        return [m["name"] for m in data["models"]]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def ollama_runner(model: str, host: str | None = None, timeout: float = 300) -> Runner:
    def run(prompt: str) -> ModelAnswer:
        base = resolve_host(host)
        body = json.dumps(
            {"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0}}
        ).encode("utf-8")
        request = urllib.request.Request(
            base + "/api/generate", data=body, headers={"Content-Type": "application/json"}
        )
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (OSError, ValueError) as e:
            raise RuntimeError(f"Ollama at {base} failed for model {model}: {e}") from e
        if not isinstance(data, dict) or not isinstance(data.get("response"), str):
            raise RuntimeError(f"Ollama at {base} returned no response for model {model}: {data!r}"[:300])
        duration = data.get("total_duration")
        seconds = duration / 1e9 if isinstance(duration, (int, float)) else time.monotonic() - started
        return ModelAnswer(text=data["response"], cost_usd=0.0, seconds=seconds)

    return run
