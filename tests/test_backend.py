import io
import json
import urllib.error

import pytest

import docsearch.cli as cli
import docsearch.ollama as ollama
from docsearch.backend import NO_BACKEND, BackendError, resolve_backend

FOUND = lambda name: "/usr/bin/claude"
MISSING = lambda name: None


def boom(*a, **k):
    raise AssertionError("must not be consulted")


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("DOCSEARCH_MODEL", raising=False)
    monkeypatch.delenv("DOCSEARCH_BACKEND", raising=False)


def test_auto_with_claude_returns_haiku():
    assert resolve_backend("auto", None, which=FOUND, list_models=boom) == ("claude", "haiku")


def test_default_value_means_no_claude_model(monkeypatch):
    assert resolve_backend("auto", "default", which=FOUND) == ("claude", None)
    monkeypatch.setenv("DOCSEARCH_MODEL", "default")
    assert resolve_backend("auto", None, which=FOUND) == ("claude", None)


def test_auto_without_claude_takes_first_non_embedding_model():
    models = lambda: ["nomic-embed-text", "qwen2.5:7b"]
    assert resolve_backend("auto", None, which=MISSING, list_models=models) == ("ollama", "qwen2.5:7b")


def test_auto_with_nothing_raises_the_message():
    expected = 'No model backend found. Install Claude Code and run "claude login", or start Ollama and run "ollama pull qwen2.5:7b".'
    assert NO_BACKEND == expected
    for names in ([], ["nomic-embed-text"]):
        with pytest.raises(BackendError) as e:
            resolve_backend("auto", None, which=MISSING, list_models=lambda: names)
        assert str(e.value) == expected


def test_explicit_backends_do_not_consult_anything():
    assert resolve_backend("claude", None, which=boom, list_models=boom) == ("claude", "haiku")
    assert resolve_backend("ollama", "m", which=boom, list_models=boom) == ("ollama", "m")
    with pytest.raises(BackendError):
        resolve_backend("ollama", None, which=boom, list_models=boom)


def _tags(monkeypatch, payload=None, error=None):
    class Response:
        def read(self):
            return json.dumps(payload).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    seen = {}

    def urlopen(url, timeout=None):
        seen["url"] = url if isinstance(url, str) else url.full_url
        if error:
            raise error
        return Response()

    monkeypatch.setattr(ollama.urllib.request, "urlopen", urlopen)
    return seen


def test_ollama_models_parses_tags_and_survives_errors(monkeypatch):
    monkeypatch.delenv("OLLAMA_HOST", raising=False)
    seen = _tags(monkeypatch, {"models": [{"name": "qwen2.5:7b"}, {"name": "nomic-embed-text"}]})
    assert ollama.ollama_models() == ["qwen2.5:7b", "nomic-embed-text"]
    assert seen["url"] == "http://localhost:11434/api/tags"
    _tags(monkeypatch, error=urllib.error.URLError("refused"))
    assert ollama.ollama_models() == []


def test_serve_prints_backend_line_and_ask_reports_missing_backend(tmp_path, monkeypatch, capsys):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    monkeypatch.setattr(cli, "_which", FOUND)
    out = io.StringIO()
    argv = ["serve", "--corpus", str(tmp_path), "--trace", str(tmp_path / "t.jsonl")]
    assert cli.main(argv, runner=lambda p: None, out=out, uvicorn_run=lambda *a, **k: None) == 0
    assert "backend: claude, model: haiku" in capsys.readouterr().out

    monkeypatch.setattr(cli, "_which", MISSING)
    monkeypatch.setattr(cli, "_list_models", lambda: [])
    code = cli.main(["ask", "alpha", "--corpus", str(tmp_path)], out=out)
    assert code != 0
    assert NO_BACKEND in capsys.readouterr().err


def test_no_server_process_or_connection_in_these_tests(monkeypatch):
    # conftest makes any real connection fail; resolving with fakes must not trigger one
    assert resolve_backend("auto", None, which=MISSING, list_models=lambda: ["m"]) == ("ollama", "m")
    with pytest.raises(AssertionError):
        ollama.urllib.request.urlopen("http://localhost:11434/api/tags")
