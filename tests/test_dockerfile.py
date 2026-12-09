from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_dockerfile_basics():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM python:3.12-slim" in text
    assert "\nUSER " in text and "USER root" not in text
    assert "EXPOSE 8000" in text
    assert "HEALTHCHECK" in text and "/health" in text
    assert '"--host","0.0.0.0"' in text.replace(" ", "")


def test_dockerignore_lists_paths():
    lines = (ROOT / ".dockerignore").read_text(encoding="utf-8").split()
    for p in (".git", ".cache", "eval/baseline", "tests"):
        assert p in lines


def test_docker_has_both_variants():
    # the image runs search only; the old full compose file runs the fake runner
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    compose = (ROOT / "deploy" / "docker-compose.full.yml").read_text(encoding="utf-8")
    assert '"serve"' in dockerfile and "--runner" not in dockerfile
    assert '"--runner", "fake"' in compose


def test_pyproject_names_the_package_explicitly():
    # a real docker build failed: setuptools found two top-level folders (corpus, docsearch)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "[tool.setuptools]" in text
    assert 'packages = ["docsearch"]' in text
