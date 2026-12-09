import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_5_dockerfile():
    text = read("Dockerfile")
    assert '"--retriever","bm25","--no-model"' in text.replace(" ", "")
    assert "EXPOSE 8000" in text
    users = re.findall(r"^USER (\S+)", text, re.M)
    assert users and "root" not in users
    assert "HEALTHCHECK" in text
    assert re.search(r"^COPY corpus\b", text, re.M)
    lowered = text.lower()
    for word in ("torch", "fastembed", "ollama"):
        assert word not in lowered


def test_6_compose():
    text = read("docker-compose.yml")
    try:
        import yaml
    except ImportError:
        yaml = None
    if yaml:
        services = yaml.safe_load(text)["services"]
        assert list(services) == ["docsearch"]
        assert "8000:8000" in services["docsearch"]["ports"]
    else:
        assert re.findall(r"^  (\w+):", text, re.M) == ["docsearch"]
        assert '"8000:8000"' in text
    for name in ("db", "prometheus", "grafana"):
        assert not re.search(rf"^  {name}:", text, re.M)
    full = read("deploy/docker-compose.full.yml")
    assert re.search(r"^  db:", full, re.M)


def test_7_dockerignore():
    lines = read(".dockerignore").split()
    for p in (".git", ".cache", "tests"):
        assert p in lines
