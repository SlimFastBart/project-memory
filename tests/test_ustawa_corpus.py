import io
import json
from pathlib import Path

import pytest

import docsearch.cli as cli
from docsearch.cli import main
from docsearch.corpus import load_corpus
from docsearch.evalset import EvalSet, check_eval_set, load_corpus_set
from test_pdf_corpus import _write_pdf

ROOT = Path(__file__).resolve().parent.parent


def _make_root(tmp_path, gold_page):
    corpus = tmp_path / "corpus" / "ustawa"
    corpus.mkdir(parents=True)
    _write_pdf(corpus / "x.pdf", ["speed limit", "parking rules"])
    questions = tmp_path / "eval" / "questions"
    questions.mkdir(parents=True)
    q = {"question": "speed limit", "files": ["ustawa/x.pdf"], "pages": [gold_page]}
    for kind, item in (
        ("questions", {"id": "m1", **q}),
        ("holdout", {"id": "h1", **q}),
        ("unanswerable", {"id": "u1", "question": "moon?"}),
    ):
        (questions / f"ustawa-{kind}.json").write_text(json.dumps([item]), encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("gold_page, recall", [(1, "1.000"), (2, "0.000")])
def test_eval_retrieval_on_ustawa_counts_pages(tmp_path, capsys, gold_page, recall):
    out = io.StringIO()
    assert main(["eval-retrieval", "--corpus", "ustawa"], out=out, root=_make_root(tmp_path, gold_page)) == 0
    assert f"Recall@5: {recall}" in out.getvalue()
    assert "not available" not in out.getvalue() + capsys.readouterr().err


def test_eval_answers_on_ustawa_uses_prefixed_paths(tmp_path, monkeypatch):
    seen = {}

    def fake_eval(questions, unanswerable, index, *args, **kwargs):
        seen["paths"] = {c.doc_path for c in index.chunks}
        raise SystemExit  # stop before reporting

    monkeypatch.setattr(cli, "evaluate_answers", fake_eval)
    monkeypatch.setattr(cli, "_resolve_model", lambda backend, model: ("claude", "fake"))
    with pytest.raises(SystemExit):
        main(["eval-answers", "--corpus", "ustawa"], runner=lambda prompt: None, out=io.StringIO(), root=_make_root(tmp_path, 1))
    assert seen["paths"] == {"ustawa/x.pdf"}


def test_real_ustawa_questions_match_the_real_pdf():
    folder = ROOT / "corpus" / "ustawa"
    if not (folder / "prawo-o-ruchu-drogowym-2024-1251.pdf").is_file():
        pytest.skip("the ustawa PDF is missing")
    docs = {d.path: d for d in load_corpus(folder, prefix="ustawa/")}
    es = load_corpus_set("ustawa", ROOT / "eval" / "questions")
    assert es.main and es.holdout
    assert check_eval_set(EvalSet(es.main, es.holdout, []), docs) == []
    for q in es.main + es.holdout:
        assert q.pages, q.id
        for f in q.files:
            lines = set(docs[f].text.splitlines())
            for page in q.pages:
                assert f"## Page {page}" in lines, f"{q.id}: no page {page}"
