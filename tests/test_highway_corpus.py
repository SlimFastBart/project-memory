import json
import re
from pathlib import Path

from docsearch.bm25 import Bm25Index
from docsearch.chunking import chunk_corpus
from docsearch.corpus import load_corpus
from docsearch.evalset import CORPORA, corpus_prefix, load_corpus_set

ROOT = Path(__file__).resolve().parent.parent
DOC = "highway/highway-code-northern-ireland-2020.pdf"


def _docs():
    return load_corpus(ROOT / "corpus" / "highway", prefix="highway/")


def test_1_corpora_and_prefix():
    assert CORPORA == ("fastapi", "docker", "ustawa", "highway")
    assert corpus_prefix("highway") == "highway/"
    assert corpus_prefix("ustawa") == "ustawa/"
    assert corpus_prefix("docker") == ""
    assert corpus_prefix(None) == ""


def test_2_question_sets():
    es = load_corpus_set("highway", ROOT / "eval" / "questions")
    assert (len(es.main), len(es.holdout), len(es.unanswerable)) == (12, 4, 5)
    for q in es.main + es.holdout:
        assert q.files == (DOC,), q.id
        assert q.pages, q.id
        assert all(isinstance(p, int) and 1 <= p <= 162 for p in q.pages), q.id


def test_3_real_pdf_loads_with_page_132():
    docs = _docs()
    assert [d.path for d in docs] == [DOC]
    text = docs[0].text
    assert "## Page 132" in text
    section = text.split("## Page 132", 1)[1]
    section = re.split(r"^## Page \d+", section, maxsplit=1, flags=re.M)[0]
    # the PDF breaks lines inside the phrase
    assert "tread depth of at least 1.6mm" in " ".join(section.split())


def test_4_bm25_finds_page_132():
    index = Bm25Index(chunk_corpus(_docs()))
    top = index.search("minimum tyre tread depth for a car", limit=5)
    assert any("Page 132" in c for r in top for c in r.chunk.headings), [r.chunk.headings for r in top]


def test_5_corpora_json():
    data = json.loads((ROOT / "corpus" / "corpora.json").read_text(encoding="utf-8"))
    assert list(data) == ["fastapi", "docker", "ustawa", "highway"]
    for name, entry in data.items():
        assert name in CORPORA
        assert entry["title"].strip()
        assert len(entry["examples"]) == 3


def test_6_deploy_files_list_highway():
    needle = "fastapi,docker,ustawa,highway"
    assert needle in (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert needle in (ROOT / "docker-compose.upload.yml").read_text(encoding="utf-8")


def test_7_notices_and_readme():
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    for s in ("Open Government Licence", "Crown copyright", "nidirect.gov.uk"):
        assert s in notices
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Highway Code" in readme
    assert not re.search(r"(?i)highway\W{0,20}\d+[.,]\d", readme)


def test_8_no_network_or_model_needed():
    # every test in this file reads local files only; the suite run covers the existing tests
    assert _docs()
