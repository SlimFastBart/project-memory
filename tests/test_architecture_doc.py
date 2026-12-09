from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "ARCHITECTURE.md"

# Names the extension points rely on; each must exist in the code.
NAMES = {
    "resolve_backend": "backend.py",
    "ollama_runner": "ollama.py",
    "build_retriever": "cli.py",
    "corpus_files": "corpus.py",
    "read_document": "corpus.py",
    "corpus_prefix": "evalset.py",
    "check_answer_gate": "gate.py",
}


def test_doc_exists():
    assert DOC.is_file()


def test_every_module_is_named():
    text = DOC.read_text(encoding="utf-8")
    modules = [
        p.name
        for p in (ROOT / "docsearch").glob("*.py")
        if p.name not in ("__init__.py", "__main__.py")
    ]
    assert modules
    missing = [m for m in modules if m not in text]
    assert not missing, missing


def test_named_functions_exist_in_code():
    text = DOC.read_text(encoding="utf-8")
    for name, module in NAMES.items():
        assert name in text, name
        source = (ROOT / "docsearch" / module).read_text(encoding="utf-8")
        assert f"def {name}" in source, (name, module)


def test_sections_in_order():
    text = DOC.read_text(encoding="utf-8")
    heads = [
        "## 1. What it is",
        "## 2. Module map",
        "## 3. Flow of one question",
        "## 4. Extension points",
        "## 5. Evaluation",
        "## 6. What is not here",
    ]
    positions = [text.index(h) for h in heads]
    assert positions == sorted(positions)
