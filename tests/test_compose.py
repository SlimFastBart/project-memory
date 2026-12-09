import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRACKED = [
    "docker-compose.yml",
    "deploy/docker-compose.full.yml",
    ".env.example",
    "deploy/prometheus.yml",
    "deploy/grafana/provisioning/datasources/prometheus.yml",
    "deploy/grafana/provisioning/dashboards/dashboards.yml",
    "deploy/grafana/dashboards/docsearch.json",
    "Dockerfile",
]


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_compose_names_services_and_image():
    text = read("deploy/docker-compose.full.yml")
    for name in ("api", "db", "prometheus", "grafana"):
        assert re.search(rf"^  {name}:", text, re.M), name
    assert "pgvector/pgvector:pg16" in text


def test_api_waits_for_healthy_db():
    api = read("deploy/docker-compose.full.yml").split("\n  db:")[0]
    assert re.search(r"depends_on:\s*\n\s+db:\s*\n\s+condition: service_healthy", api)


def test_prometheus_scrapes_api_metrics():
    text = read("deploy/prometheus.yml")
    assert "api:8000" in text
    assert "/metrics" in text


def test_dashboard_json_has_required_panels():
    data = json.loads(read("deploy/grafana/dashboards/docsearch.json"))
    exprs = [t["expr"] for p in data["panels"] for t in p["targets"]]
    assert any("docsearch_questions_total" in e for e in exprs)
    assert any("histogram_quantile" in e for e in exprs)


def test_env_example_exists_and_env_ignored():
    assert (ROOT / ".env.example").is_file()
    assert ".env" in read(".gitignore").splitlines()


def test_no_real_password_in_tracked_files():
    pattern = re.compile(r"(?i)(password|secret|token)\s*[:=]\s*([^\s#]+)")
    allowed = {"change-me-db", "change-me-grafana"}
    for rel in TRACKED:
        for m in pattern.finditer(read(rel)):
            value = m.group(2).strip("\"',")
            ok = value in allowed or value.startswith(("$", "<")) or ":-" in value
            assert ok or "change-me-db" in value, (rel, m.group(0))


def test_compose_tests_need_no_docker_or_network():
    src = read("tests/test_compose.py")
    for module in ("subprocess", "socket", "urllib", "requests"):
        assert not re.search(rf"^\s*(import|from) {module}\b", src, re.M)
