import json
from collections import Counter
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Question:
    id: str
    text: str
    files: tuple[str, ...]
    pages: tuple[int, ...] = ()


CORPORA = ("fastapi", "docker", "ustawa", "highway")


@dataclass(frozen=True)
class EvalSet:
    main: list[Question]
    holdout: list[Question]
    unanswerable: list[Question]


def load_questions(path: Path) -> list[Question]:
    path = Path(path)
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [
        Question(d["id"], d["question"], tuple(d.get("files", ())), tuple(d.get("pages", ())))
        for d in data
    ]


def unknown_corpus(name: str) -> str:
    return f"unknown corpus {name!r}: choose one of {', '.join(CORPORA)}"


def corpus_prefix(name: str | None) -> str:
    """The ustawa and highway question files name documents as "NAME/FILE"."""
    return f"{name}/" if name in ("ustawa", "highway") else ""


def load_corpus_set(name: str, questions_dir: Path = Path("eval/questions")) -> EvalSet:
    if name not in CORPORA:
        raise ValueError(unknown_corpus(name))
    root = Path(questions_dir)
    return EvalSet(
        *(load_questions(root / f"{name}-{kind}.json") for kind in ("questions", "holdout", "unanswerable"))
    )


def load_eval_set(root: Path) -> EvalSet:
    root = Path(root)
    return EvalSet(
        load_questions(root / "questions.json"),
        load_questions(root / "holdout.json"),
        load_questions(root / "unanswerable.json"),
    )


def check_eval_set(es: EvalSet, doc_paths: Collection[str]) -> list[str]:
    problems = []
    known = set(doc_paths)
    answerable = es.main + es.holdout
    everything = answerable + es.unanswerable

    for qid, n in Counter(q.id for q in everything).items():
        if n > 1:
            problems.append(f"{qid}: id used {n} times")

    for q in everything:
        if not q.text.strip():
            problems.append(f"{q.id}: empty question text")

    for q in answerable:
        if not q.files:
            problems.append(f"{q.id}: answerable question has no files")
        for f in q.files:
            if f not in known:
                problems.append(f"{q.id}: file not in corpus: {f}")

    for q in es.unanswerable:
        if q.files:
            problems.append(f"{q.id}: unanswerable question has files")

    seen: dict[str, str] = {}
    for q in everything:
        key = q.text.strip().lower()
        if not key:
            continue
        if key in seen:
            problems.append(f"{q.id}: same question text as {seen[key]}")
        else:
            seen[key] = q.id

    return problems
