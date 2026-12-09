import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _methods() -> str:
    match = re.search(r"^## How the results were measured.*?$(.*?)(?=^## |\Z)", README, re.S | re.M)
    assert match, "section heading missing"
    return match.group(1)


def test_methods_section_sits_between_results_and_limits():
    headings = re.findall(r"^## (.+)$", README, re.M)
    i = headings.index("How the results were measured")
    assert headings[i - 1] == "Measured results"
    assert headings[i + 1].startswith("Limits")


def test_methods_names_both_baseline_comparison_files():
    section = _methods()
    assert "eval/baseline/qfirst-vs-classic.md" in section
    assert "eval/baseline/rewrite-vs-baseline.md" in section


def test_methods_states_judge_human_agreement_not_measured():
    assert "Agreement between the judge and a human was not measured." in _methods()
