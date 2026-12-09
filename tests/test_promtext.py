from docsearch.promtext import Metrics
from docsearch.trace import TraceEntry

ENTRIES = [
    TraceEntry("t", 5, 3, False, False, 0.02, 0.4),
    TraceEntry("t", 5, 3, True, False, 0.01, 3.0),
    TraceEntry("t", 5, 0, False, True, 0.0, 40.0),
]


def _values(text):
    return {
        line.rsplit(" ", 1)[0]: float(line.rsplit(" ", 1)[1])
        for line in text.splitlines()
        if not line.startswith("#")
    }


def test_render_counters_and_cumulative_histogram():
    m = Metrics()
    for e in ENTRIES:
        m.record(e)
    v = _values(m.render())
    assert v["docsearch_questions_total"] == 3
    assert v["docsearch_refusals_total"] == 1
    assert v["docsearch_errors_total"] == 1
    assert abs(v["docsearch_cost_usd_total"] - 0.03) < 1e-9
    assert v['docsearch_latency_seconds_bucket{le="0.5"}'] == 1
    assert v['docsearch_latency_seconds_bucket{le="1"}'] == 1
    assert v['docsearch_latency_seconds_bucket{le="5"}'] == 2
    assert v['docsearch_latency_seconds_bucket{le="30"}'] == 2
    assert v['docsearch_latency_seconds_bucket{le="+Inf"}'] == 3
    assert v["docsearch_latency_seconds_count"] == 3
    assert abs(v["docsearch_latency_seconds_sum"] - 43.4) < 1e-9


def test_help_and_type_for_every_metric():
    text = Metrics().render()
    for name, kind in (
        ("docsearch_questions_total", "counter"),
        ("docsearch_refusals_total", "counter"),
        ("docsearch_errors_total", "counter"),
        ("docsearch_cost_usd_total", "counter"),
        ("docsearch_latency_seconds", "histogram"),
    ):
        assert f"# HELP {name} " in text
        assert f"# TYPE {name} {kind}" in text


def test_from_entries_matches_recording_one_by_one():
    m = Metrics()
    for e in ENTRIES:
        m.record(e)
    assert Metrics.from_entries(ENTRIES).render() == m.render()
