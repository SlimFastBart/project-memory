import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    match = re.search(rf"^## {re.escape(heading)}.*?$(.*?)(?=^## |\Z)", text, re.S | re.M)
    assert match, heading
    return match.group(1)


def _baseline_numbers() -> list[float]:
    numbers: list[float] = []

    def walk(node):
        if isinstance(node, dict):
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
        elif isinstance(node, float):
            numbers.append(node)

    for path in (ROOT / "eval" / "baseline").rglob("*.json"):
        walk(json.loads(path.read_text(encoding="utf-8")))
    return numbers


def test_readme_has_sections_and_strings():
    for heading in (
        "Quick start",
        "Use it on your own files",
        "How it works",
        "Measured results",
        "Limits",
        "Built with",
        "Licence",
    ):
        assert re.search(rf"^## {heading}", README, re.M), heading
    for text in ("docker compose up", "search_docs", "refresh_docs", "localhost:8000", "spec-forge"):
        assert text in README, text


def test_readme_sections_in_order():
    headings = re.findall(r"^## (.+)$", README, re.M)
    order = ["Quick start", "Use it on your own files", "How it works", "Measured results", "Limits", "Built with", "Licence"]
    positions = [next(i for i, h in enumerate(headings) if h.startswith(name)) for name in order]
    assert positions == sorted(positions)


def test_measured_numbers_come_from_baseline_files():
    # a number glued to a letter is part of a name (qwen2.5:7b), not a measurement
    numbers = re.findall(r"(?<![\w.])\d+\.\d+", _section(README, "Measured results"))
    assert numbers
    stored = _baseline_numbers()
    for text in numbers:
        value = float(text)
        assert any(abs(value - s) <= 0.0006 for s in stored), text


def _highway_section() -> str:
    match = re.search(r"^### The Highway Code.*?$(.*?)(?=^##+ |\Z)", _section(README, "Measured results"), re.S | re.M)
    assert match, "The Highway Code"
    return match.group(1)


def test_highway_section_has_retriever_and_model_rows():
    section = _highway_section()
    for row in ("| bm25 |", "| hybrid |", "| Claude |", "| qwen2.5:7b |"):
        assert row in section, row


def test_highway_tables_have_enough_baseline_numbers():
    numbers = re.findall(r"(?<![\w.])\d+\.\d+", _highway_section())
    assert len(numbers) >= 20
    stored = _baseline_numbers()
    for text in numbers:
        assert any(abs(float(text) - s) <= 0.0006 for s in stored), text


def test_limits_cover_highway_honestly():
    limits = _section(README, "Limits")
    assert "not in this README yet" not in README
    assert "before any retrieval was run" in limits


def test_readme_has_no_placeholders_or_local_paths():
    assert "TODO" not in README
    assert "work in progress" not in README.lower()
    for path in ("C:\\", "/home/", "E:\\"):
        assert path not in README, path


def test_notices_name_corpora_and_licences():
    text = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    for needle in ("FastAPI", "Docker", "Polish traffic act", "MIT", "Apache", "art. 4"):
        assert needle in text, needle


def test_state_has_date_ids_and_publication():
    text = (ROOT / "docs" / "STATE.md").read_text(encoding="utf-8")
    for needle in (
        "2026-12-07",
        "58e3da69-b87c-4828-a564-1cd2ee185621",
        "07f1d5da-aae7-4bfa-b0fb-664ce016479b",
        "publication",
    ):
        assert needle in text, needle


def test_tracked_files_have_no_private_strings():
    try:
        out = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git is not available")
    # the strings are built in pieces so that this file does not contain them
    private = ["C:" + "\\Users", "bar" + "to", "lum" + "ion", "vos" + "tok", "E:" + "\\Godot"]
    allowed = ("docs/Reports/", "docs/Tasks/", "docs/DECISIONS.md", "docs/STATE.md")
    hits = []
    for name in out.splitlines():
        if name.startswith(allowed):
            continue
        try:
            content = (ROOT / name).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        hits += [f"{name}: {s}" for s in private if s in content]
    assert not hits, hits
