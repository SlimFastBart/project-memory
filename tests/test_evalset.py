import json
from pathlib import Path

from docsearch.evalset import (
    EvalSet,
    Question,
    check_eval_set,
    load_eval_set,
    load_questions,
)

ROOT = Path(__file__).resolve().parent.parent


def _write(path, items):
    path.write_text(json.dumps(items), encoding="utf-8")


def _clean():
    return EvalSet(
        main=[Question("q1", "What is A?", ("a.md",))],
        holdout=[Question("h1", "What is B?", ("b.md",))],
        unanswerable=[Question("u1", "What is the moon?", ())],
    )


def test_load_questions_tuple_and_missing(tmp_path):
    p = tmp_path / "q.json"
    _write(p, [{"id": "q1", "question": "Why?", "files": ["a.md", "b.md"]}])
    qs = load_questions(p)
    assert qs == [Question("q1", "Why?", ("a.md", "b.md"))]
    assert isinstance(qs[0].files, tuple)
    assert load_questions(tmp_path / "nope.json") == []


def test_load_eval_set_reads_three_files(tmp_path):
    _write(tmp_path / "questions.json", [{"id": "q1", "question": "A?", "files": ["a.md"]}])
    _write(tmp_path / "holdout.json", [{"id": "h1", "question": "B?", "files": ["b.md"]}])
    _write(tmp_path / "unanswerable.json", [{"id": "u1", "question": "C?", "files": []}])
    es = load_eval_set(tmp_path)
    assert [q.id for q in es.main] == ["q1"]
    assert [q.id for q in es.holdout] == ["h1"]
    assert [q.id for q in es.unanswerable] == ["u1"]


def test_check_reports_each_problem_with_id():
    es = EvalSet(
        main=[
            Question("dup", "First?", ("a.md",)),
            Question("empty", "  ", ("a.md",)),
            Question("nofiles", "Third?", ()),
            Question("badfile", "Fourth?", ("zzz.md",)),
            Question("rep1", "Same Text", ("a.md",)),
        ],
        holdout=[
            Question("dup", "Fifth?", ("b.md",)),
            Question("rep2", " same text ", ("b.md",)),
        ],
        unanswerable=[Question("hasfiles", "Sixth?", ("a.md",))],
    )
    problems = check_eval_set(es, {"a.md", "b.md"})

    def has(qid, word):
        return any(qid in p and word in p for p in problems)

    assert has("dup", "id")
    assert has("empty", "empty")
    assert has("nofiles", "no files")
    assert has("badfile", "zzz.md")
    assert has("hasfiles", "unanswerable")
    assert has("rep2", "rep1")


def test_check_clean_set_is_empty():
    assert check_eval_set(_clean(), {"a.md", "b.md"}) == []


def test_real_question_sets_match_real_corpora():
    # ustawa file names start with "ustawa/", so they resolve from corpus/
    corpora = {
        "fastapi": ("corpus/fastapi", (40, 10, 10)),
        "docker": ("corpus/docker", (12, 4, 12)),
        "ustawa": ("corpus", (12, 4, 4)),
        "highway": ("corpus", (12, 4, 5)),
    }
    for name, (base, counts) in corpora.items():
        texts = []
        for kind, count in zip(("questions", "holdout", "unanswerable"), counts):
            label = f"{name}-{kind}.json"
            items = json.loads((ROOT / "eval" / "questions" / label).read_text(encoding="utf-8"))
            assert len(items) == count, label
            ids = [q["id"] for q in items]
            assert len(set(ids)) == len(ids), label
            for q in items:
                assert q["question"].strip(), (label, q["id"])
                texts.append(q["question"].strip().lower())
                # some unanswerable files leave "files" out
                if kind == "unanswerable":
                    assert not q.get("files"), (label, q["id"])
                    continue
                assert q["files"], (label, q["id"])
                for f in q["files"]:
                    assert isinstance(f, str), (label, q["id"])
                    assert (ROOT / base / f).is_file(), (label, q["id"], f)
        assert len(set(texts)) == len(texts), name
