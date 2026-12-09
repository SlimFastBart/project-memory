import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class TraceEntry:
    timestamp: str
    question_chars: int
    sources: int
    refused: bool
    error: bool
    cost_usd: float
    seconds: float
    model: str | None = None


def append_trace(path: Path, entry: TraceEntry) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")


def read_trace(path: Path) -> list[TraceEntry]:
    entries = []
    with Path(path).open(encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                entries.append(TraceEntry(**json.loads(line)))
            except (ValueError, TypeError) as e:
                raise ValueError(f"line {number}: malformed trace entry") from e
    return entries
