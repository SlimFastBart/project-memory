import json
import re
import subprocess
from dataclasses import dataclass
from typing import Callable, Sequence

from docsearch.bm25 import Result
from docsearch.retrieval import Retriever

REFUSAL = "I don't know based on the documentation."
NO_ANSWER = "NO_ANSWER:"

# Keeps user-level hooks and plugins out of every `claude -p` call (DECISIONS 017).
CLAUDE_ISOLATION_ARGS = ["--setting-sources", "project", "--settings", '{"disableAllHooks": true}']

SYSTEM_PROMPT = (
    "You answer questions about technical documentation. Use only the documentation fragments "
    "given in the message, and cite the fragments you used as [n]."
)


@dataclass(frozen=True)
class ModelAnswer:
    text: str
    cost_usd: float
    seconds: float


Runner = Callable[[str], ModelAnswer]


@dataclass(frozen=True)
class Reply:
    answer: str
    sources: list[Result]
    cost_usd: float
    seconds: float
    refused: bool = False


def split_refusal(text: str) -> tuple[bool, str]:
    stripped = text.strip()
    if stripped.startswith(NO_ANSWER):
        return True, stripped[len(NO_ANSWER):].strip()
    if stripped == REFUSAL:
        return True, REFUSAL
    return False, text


def parse_claude_output(stdout: str) -> ModelAnswer:
    data = json.loads(stdout)
    return ModelAnswer(
        text=data.get("result", ""),
        cost_usd=float(data.get("total_cost_usd", 0.0)),
        seconds=float(data.get("duration_ms", 0.0)) / 1000,
    )


DEFAULT_MODEL = "haiku"


def run_claude(prompt: str, model: str | None = DEFAULT_MODEL) -> ModelAnswer:
    # "default" (or None) passes no --model flag: the account's default model is used.
    model_args = ["--model", model] if model not in (None, "default") else []
    proc = subprocess.run(
        ["claude", "-p", "--output-format", "json", *CLAUDE_ISOLATION_ARGS,
         "--tools", "", "--system-prompt", SYSTEM_PROMPT, *model_args],
        input=prompt,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr)
    return parse_claude_output(proc.stdout)


def make_runner(model: str | None = DEFAULT_MODEL) -> Runner:
    return lambda prompt: run_claude(prompt, model)


def _shorten(text: str, max_chars: int | None) -> str:
    if max_chars is None or len(text) <= max_chars:
        return text
    # cut at the last whitespace within the limit; with no whitespace, hard cut
    spaces = list(re.finditer(r"\s", text[: max_chars + 1]))
    head = text[: spaces[-1].start()] if spaces else text[:max_chars]
    return head.rstrip() + " ..."


PROMPT_STYLES = ("classic", "question-first")


def _fragment_lines(results: Sequence[Result], max_chars: int | None) -> list[str]:
    parts = []
    for i, r in enumerate(results, 1):
        c = r.chunk
        parts.append(f"[{i}] {c.doc_path} | {' > '.join(c.headings)}")
        parts.append(_shorten(c.text, max_chars))
        parts.append("")
    return parts


def build_prompt(
    question: str, results: Sequence[Result], max_chars: int | None = None, style: str = "classic"
) -> str:
    if style not in PROMPT_STYLES:
        raise ValueError(f"unknown prompt style: {style}")
    if style == "question-first":
        parts = [
            f"Question: {question}",
            "",
            "Documentation fragments (numbered in order of relevance; fragment 1 is the best match):",
            "",
            *_fragment_lines(results, max_chars),
            "Rules:",
            "- Answer only from the fragments above.",
            "- When the fragments do contain the answer, write the answer as full sentences in your own words. After each sentence put the number of the fragment it comes from in square brackets, like [2]. Never reply with only numbers.",
            "- Copy the number from the line that starts the fragment you used, not from anywhere else. Do not cite a fragment that does not contain the facts of your sentence.",
            f"- If the fragments do not contain the answer, reply with {NO_ANSWER} followed by the sentence "
            f'"{REFUSAL}" written in the language of the question, and nothing else.',
            "- Answer in the language of the question.",
            f"Question again: {question}",
        ]
        return "\n".join(parts)
    parts = ["Documentation fragments:", "", *_fragment_lines(results, max_chars)]
    parts += [
        f"Question: {question}",
        "",
        "Rules:",
        "- Answer only from the fragments above.",
        "- When the fragments do contain the answer, write the answer as full sentences in your own words. After each sentence put the number of the fragment it comes from in square brackets, like [2]. Never reply with only numbers.",
        f"- If the fragments do not contain the answer, reply with {NO_ANSWER} followed by the sentence "
        f'"{REFUSAL}" written in the language of the question, and nothing else.',
        "- Answer in the language of the question.",
    ]
    return "\n".join(parts)


def cited_numbers(answer: str, count: int) -> list[int]:
    seen: list[int] = []
    for m in re.finditer(r"\[(\d+)\]", answer):
        n = int(m.group(1))
        if 1 <= n <= count and n not in seen:
            seen.append(n)
    return seen


def ask(
    question: str,
    index: Retriever,
    runner: Runner,
    limit: int = 5,
    max_chars: int | None = None,
    prompt_style: str = "classic",
) -> Reply:
    results = index.search(question, limit)
    if not results:
        return Reply(REFUSAL, [], 0.0, 0.0, True)
    model = runner(build_prompt(question, results, max_chars, prompt_style))
    refused, text = split_refusal(model.text)
    sources = [] if refused else [results[n - 1] for n in cited_numbers(text, len(results))]
    return Reply(text, sources, model.cost_usd, model.seconds, refused)
