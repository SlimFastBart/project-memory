import io

from docsearch.ask import ModelAnswer
from docsearch.cli import main

CHINESE = "我不知道基于这些文档。"
POLISH = "Zażółć gęślą jaźń [1]."


def _run(tmp_path, answer, encoding):
    (tmp_path / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    raw = io.BytesIO()
    out = io.TextIOWrapper(raw, encoding=encoding)
    code = main(
        ["ask", "alpha", "--corpus", str(tmp_path), "--backend", "claude"],
        runner=lambda prompt: ModelAnswer(answer, 0.0, 0.0),
        out=out,
    )
    out.flush()
    return code, raw.getvalue().decode(encoding)


def test_chinese_answer_on_cp1250_console_does_not_crash(tmp_path):
    code, text = _run(tmp_path, CHINESE, "cp1250")
    assert code == 0
    assert text.splitlines()[0] == "?" * len(CHINESE)
    assert "Sources:" in text


def test_polish_answer_on_cp1250_is_unchanged(tmp_path):
    code, text = _run(tmp_path, POLISH, "cp1250")
    assert code == 0
    assert text.splitlines()[0] == POLISH


def test_ascii_answer_is_unchanged(tmp_path):
    code, text = _run(tmp_path, "plain answer [1]", "cp1250")
    assert code == 0
    assert text.splitlines()[0] == "plain answer [1]"
