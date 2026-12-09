from pathlib import Path

from docsearch.corpus import load_corpus


def test_paths_sorted_with_subfolder(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.md").write_text("# B\nx", encoding="utf-8")
    (tmp_path / "a.md").write_text("# A\nx", encoding="utf-8")
    assert [d.path for d in load_corpus(tmp_path)] == ["a.md", "sub/b.md"]


def test_title_rules(tmp_path):
    (tmp_path / "a.md").write_text("intro\n#  Real title \nbody", encoding="utf-8")
    (tmp_path / "plain.md").write_text("text only", encoding="utf-8")
    (tmp_path / "sec.md").write_text("## Not a title\nbody", encoding="utf-8")
    titles = {d.path: d.title for d in load_corpus(tmp_path)}
    assert titles == {"a.md": "Real title", "plain.md": "plain", "sec.md": "sec"}


def test_skips_empty_and_non_md(tmp_path):
    (tmp_path / "empty.md").write_text("", encoding="utf-8")
    (tmp_path / "blank.md").write_text(" \n\t\n", encoding="utf-8")
    (tmp_path / "LICENSE-X").write_text("licence", encoding="utf-8")
    (tmp_path / "pic.png").write_bytes(b"\x89PNG")
    (tmp_path / "ok.md").write_text("hello", encoding="utf-8")
    assert [d.path for d in load_corpus(tmp_path)] == ["ok.md"]


def test_missing_folder(tmp_path):
    assert load_corpus(tmp_path / "nope") == []


def test_bad_utf8_loads(tmp_path):
    (tmp_path / "bad.md").write_bytes(b"# T\nbad \xff\xfe bytes")
    docs = load_corpus(tmp_path)
    assert len(docs) == 1
    assert docs[0].title == "T"
    assert "�" in docs[0].text


def test_real_corpus_sanity():
    root = Path(__file__).resolve().parent.parent / "corpus" / "fastapi"
    docs = load_corpus(root)
    assert len(docs) >= 100
    assert all(d.title and d.text for d in docs)
