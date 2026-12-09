import pytest

from docsearch.ask import ModelAnswer
from docsearch.bm25 import Result
from docsearch.chunking import Chunk
from docsearch.judge import (
    Claim,
    build_judge_prompt,
    judge,
    parse_judge_output,
    score_claims,
    spread,
)

GOOD = (
    '[{"claim": "a", "cited": [1], "supported": true, "cited_ok": true},'
    ' {"claim": "b", "cited": [2], "supported": true, "cited_ok": false},'
    ' {"claim": "c", "cited": [], "supported": false, "cited_ok": false},'
    ' {"claim": "d", "cited": [1], "supported": false, "cited_ok": false}]'
)
# faithfulness 2/4, citation accuracy 1/3
GOOD_SCORES = (0.5, 1 / 3)


def results():
    return [
        Result(Chunk("a", "path/one.md", "One", ("One", "Sub"), "alpha text"), 1.0),
        Result(Chunk("b", "path/two.md", "Two", ("Two",), "beta text"), 0.5),
    ]


def seq_runner(texts):
    it = iter(texts)
    return lambda prompt: ModelAnswer(next(it), 0.0, 0.0)


def test_prompt_contains_fragments_answer_and_json_only():
    p = build_judge_prompt("My answer [1].", results())
    for s in ["[1]", "[2]", "path/one.md", "path/two.md", "alpha text", "beta text", "My answer [1]."]:
        assert s in p
    assert "only a JSON list" in p


def test_parse_wrapped_defaults_and_errors():
    claims = parse_judge_output('Here you go:\n[{"claim": "x"}]\nDone')
    assert claims == [Claim("x", (), False, False)]
    full = parse_judge_output(GOOD)
    assert full[0] == Claim("a", (1,), True, True)
    for bad in ["no json", "[not json]", ""]:
        with pytest.raises(ValueError):
            parse_judge_output(bad)


def test_score_claims():
    f, c = score_claims(parse_judge_output(GOOD))
    assert f == pytest.approx(GOOD_SCORES[0])
    assert c == pytest.approx(GOOD_SCORES[1])
    assert score_claims([]) == (0.0, None)
    assert score_claims([Claim("x", (), True, False)]) == (1.0, None)
    assert score_claims([Claim("x", (1,), True, False)]) == (1.0, 0.0)


def test_judge_runs_and_skips_garbage():
    r = judge("ans", results(), seq_runner([GOOD] * 3))
    assert r.faithfulness == pytest.approx(GOOD_SCORES[0])
    assert r.citation_accuracy == pytest.approx(GOOD_SCORES[1])
    assert len(r.claims) == 4

    all_ok = '[{"claim": "a", "cited": [1], "supported": true, "cited_ok": true}]'
    r = judge("ans", results(), seq_runner(["garbage", GOOD, all_ok]))
    assert r.faithfulness == pytest.approx((0.5 + 1.0) / 2)
    assert r.citation_accuracy == pytest.approx((1 / 3 + 1.0) / 2)
    assert len(r.claims) == 4

    r = judge("ans", results(), seq_runner(["x", "y", "z"]))
    assert (r.faithfulness, r.citation_accuracy, r.claims) == (0.0, None, [])

    uncited = '[{"claim": "a", "cited": [], "supported": true, "cited_ok": false}]'
    r = judge("ans", results(), seq_runner([uncited] * 3))
    assert (r.faithfulness, r.citation_accuracy) == (1.0, None)
    r = judge("ans", results(), seq_runner([uncited, all_ok, uncited]))
    assert r.citation_accuracy == pytest.approx(1.0)
    assert r.faithfulness == pytest.approx(1.0)


def test_spread():
    assert spread([0.2, 0.9, 0.5]) == pytest.approx(0.7)
    assert spread([0.4]) == 0.0
    assert spread([]) == 0.0
