from docsearch.ask import REFUSAL, ModelAnswer
from docsearch.bm25 import Bm25Index
from docsearch.chunking import Chunk
from docsearch.evalset import Question
from docsearch.refusal import refusal_rate


def _index():
    return Bm25Index([Chunk("d.md#0", "d.md", "T", ("T",), "type hint annotations")])


def _q(i, text):
    return Question(i, text, ())


def test_refusal_rate_counts_marked_refusal_in_any_language():
    runner = lambda p: ModelAnswer("NO_ANSWER: Nie wiem.", 0.0, 0.0)
    assert refusal_rate([_q("u1", "type hint")], _index(), runner) == (1.0, [])


def test_always_refusing_runner():
    qs = [_q("u1", "type hint"), _q("u2", "annotations")]
    assert refusal_rate(qs, _index(), lambda p: ModelAnswer(REFUSAL, 0.0, 0.0)) == (1.0, [])

    def boom(prompt):
        raise AssertionError("runner called")

    assert refusal_rate([_q("u3", "zzz")], _index(), boom) == (1.0, [])


def test_mixed_answers():
    qs = [_q("u1", "type hint"), _q("u2", "annotations"), _q("u3", "zzz"), _q("u4", "type")]

    def runner(prompt):
        if "Question: type hint" in prompt:
            return ModelAnswer("Use a hint [1].", 0.0, 0.0)
        return ModelAnswer(REFUSAL, 0.0, 0.0)

    rate, bad = refusal_rate(qs, _index(), runner)
    assert rate == 0.75
    assert bad == ["u1"]


def test_no_questions():
    assert refusal_rate([], _index(), lambda p: ModelAnswer("x", 0.0, 0.0)) == (0.0, [])
