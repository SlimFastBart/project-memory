import threading
from typing import Iterable

from docsearch.trace import TraceEntry

BUCKETS = (0.5, 1, 2, 5, 10, 30)


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._questions = 0
        self._refused = 0
        self._errors = 0
        self._cost = 0.0
        self._seconds = 0.0
        self._buckets = [0] * len(BUCKETS)

    def record(self, entry: TraceEntry) -> None:
        with self._lock:
            self._questions += 1
            self._refused += entry.refused
            self._errors += entry.error
            self._cost += entry.cost_usd
            self._seconds += entry.seconds
            for i, bound in enumerate(BUCKETS):
                if entry.seconds <= bound:
                    self._buckets[i] += 1

    @classmethod
    def from_entries(cls, entries: Iterable[TraceEntry]) -> "Metrics":
        metrics = cls()
        for entry in entries:
            metrics.record(entry)
        return metrics

    def render(self) -> str:
        with self._lock:
            lines = []
            for name, help_text, value in (
                ("docsearch_questions_total", "Questions asked.", self._questions),
                ("docsearch_refusals_total", "Questions the model refused to answer.", self._refused),
                ("docsearch_errors_total", "Questions that failed with a model error.", self._errors),
                ("docsearch_cost_usd_total", "Model cost in US dollars.", self._cost),
            ):
                lines += [f"# HELP {name} {help_text}", f"# TYPE {name} counter", f"{name} {value}"]
            name = "docsearch_latency_seconds"
            lines += [f"# HELP {name} Time to answer a question in seconds.", f"# TYPE {name} histogram"]
            for bound, count in zip(BUCKETS, self._buckets):
                lines.append(f'{name}_bucket{{le="{bound}"}} {count}')
            lines.append(f'{name}_bucket{{le="+Inf"}} {self._questions}')
            lines.append(f"{name}_sum {self._seconds}")
            lines.append(f"{name}_count {self._questions}")
            return "\n".join(lines) + "\n"
