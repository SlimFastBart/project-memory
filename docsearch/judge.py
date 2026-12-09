import json
from dataclasses import dataclass
from typing import Sequence

from docsearch.ask import Runner
from docsearch.bm25 import Result


@dataclass(frozen=True)
class Claim:
    text: str
    cited: tuple[int, ...]
    supported: bool
    cited_ok: bool


@dataclass(frozen=True)
class JudgeResult:
    faithfulness: float
    citation_accuracy: float | None
    claims: list[Claim]
    judged: bool = True
    cost_usd: float = 0.0


def build_judge_prompt(answer: str, results: Sequence[Result]) -> str:
    parts = ["Documentation fragments:", ""]
    for i, r in enumerate(results, 1):
        c = r.chunk
        parts.append(f"[{i}] {c.doc_path} | {' > '.join(c.headings)}")
        parts.append(c.text)
        parts.append("")
    parts += [
        "Answer to judge:",
        answer,
        "",
        "Task: split the answer into separate claims. For each claim decide:",
        "- supported: true if some fragment above supports the claim.",
        "- cited_ok: true if one of the fragments listed in cited supports the claim.",
        "Reply with only a JSON list, no other text, of objects like:",
        '{"claim": "text", "cited": [1], "supported": true, "cited_ok": true}',
        'where "cited" lists the fragment numbers the answer gives for that claim.',
    ]
    return "\n".join(parts)


def parse_judge_output(text: str) -> list[Claim]:
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end < start:
        raise ValueError("no JSON list in judge output")
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError as e:
        raise ValueError(f"invalid JSON in judge output: {e}") from e
    if not isinstance(data, list):
        raise ValueError("judge output is not a list")
    claims = []
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("judge claim is not an object")
        claims.append(
            Claim(
                text=str(item.get("claim", "")),
                cited=tuple(int(n) for n in item.get("cited") or ()),
                supported=bool(item.get("supported", False)),
                cited_ok=bool(item.get("cited_ok", False)),
            )
        )
    return claims


def score_claims(claims: Sequence[Claim]) -> tuple[float, float | None]:
    if not claims:
        return 0.0, None
    faithfulness = sum(c.supported for c in claims) / len(claims)
    cited = [c for c in claims if c.cited]
    accuracy = sum(c.cited_ok for c in cited) / len(cited) if cited else None
    return faithfulness, accuracy


def judge(
    answer: str, results: Sequence[Result], runner: Runner, repeats: int = 3
) -> JudgeResult:
    prompt = build_judge_prompt(answer, results)
    scores: list[tuple[float, float | None]] = []
    first: list[Claim] = []
    cost = 0.0
    for _ in range(repeats):
        try:
            reply = runner(prompt)
            cost += reply.cost_usd
            claims = parse_judge_output(reply.text)
        except ValueError:
            continue
        if not claims:  # "[]" judges nothing, like unparsable output
            continue
        if not scores:
            first = claims
        scores.append(score_claims(claims))
    if not scores:
        return JudgeResult(0.0, None, [], False, cost)
    accuracies = [s[1] for s in scores if s[1] is not None]
    return JudgeResult(
        sum(s[0] for s in scores) / len(scores),
        sum(accuracies) / len(accuracies) if accuracies else None,
        first,
        True,
        cost,
    )


def spread(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    return max(values) - min(values)
