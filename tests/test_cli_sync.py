import io
import re

from docsearch.cli import main


def fake_embedder(texts):
    return [[float(len(t)), 1.0] for t in texts]


def test_sync_command(tmp_path, capsys):
    corpus = tmp_path / "docs"
    corpus.mkdir()
    (corpus / "a.md").write_text("# Alpha\n\nalpha text\n", encoding="utf-8")
    (corpus / "b.md").write_text("# Bravo\n\nbravo text\n", encoding="utf-8")
    args = ["sync", "--corpus", str(corpus), "--state", str(tmp_path / "state")]

    def run():
        out = io.StringIO()
        assert main(args, out=out, embedder=fake_embedder) == 0
        return out.getvalue().strip()

    assert re.fullmatch(r"added 2 changed 0 removed 0 embedded \d+ reused 0 in [0-9.]+ s", run())
    assert re.fullmatch(r"added 0 changed 0 removed 0 embedded 0 reused \d+ in [0-9.]+ s", run())

    assert main(["sync", "--corpus", str(corpus)], embedder=fake_embedder) == 2
    assert "usage:" in capsys.readouterr().err
