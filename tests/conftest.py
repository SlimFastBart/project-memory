import pytest

import docsearch.cli as cli
import docsearch.ollama as ollama


@pytest.fixture(autouse=True)
def hermetic_backend(monkeypatch):
    """The default backend is auto: by default tests see `claude` installed and no Ollama, and cannot reach one."""
    monkeypatch.setattr(cli, "_which", lambda name: "claude")

    def no_connection(*a, **k):
        raise AssertionError("real connection")

    monkeypatch.setattr(cli, "_list_models", no_connection)
    monkeypatch.setattr(ollama.urllib.request, "urlopen", no_connection)
