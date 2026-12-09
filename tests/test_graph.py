import importlib
import sys
import types

import pytest

from docsearch.ask import REFUSAL, ModelAnswer, ask
from docsearch.bm25 import Result
from docsearch.chunking import Chunk

START, END = "__start__", "__end__"


class FakeStateGraph:
    """The small part of langgraph's StateGraph that docsearch.graph uses."""

    def __init__(self, schema):
        self.nodes, self.edges, self.cond = {}, {}, {}

    def add_node(self, name, fn):
        self.nodes[name] = fn

    def add_edge(self, a, b):
        self.edges[a] = b

    def add_conditional_edges(self, a, fn, mapping):
        self.cond[a] = (fn, mapping)

    def compile(self):
        return self

    def invoke(self, state):
        state, node = dict(state), self.edges[START]
        while node != END:
            state.update(self.nodes[node](state))
            if node in self.cond:
                fn, mapping = self.cond[node]
                node = mapping[fn(state)]
            else:
                node = self.edges[node]
        return state


@pytest.fixture
def langgraph(monkeypatch):
    try:
        import langgraph.graph  # noqa: F401
    except ImportError:
        pkg, mod = types.ModuleType("langgraph"), types.ModuleType("langgraph.graph")
        mod.StateGraph, mod.START, mod.END = FakeStateGraph, START, END
        pkg.graph = mod
        monkeypatch.setitem(sys.modules, "langgraph", pkg)
        monkeypatch.setitem(sys.modules, "langgraph.graph", mod)


class Index:
    def __init__(self, results):
        self.results = results

    def search(self, question, limit):
        return self.results[:limit]


def _results():
    return [
        Result(Chunk("a.md#0", "a.md", "A", ("A",), "alpha text"), 1.0),
        Result(Chunk("b.md#0", "b.md", "B", ("B",), "beta text"), 0.5),
    ]


def test_import_without_langgraph(monkeypatch):
    monkeypatch.setitem(sys.modules, "langgraph", None)
    monkeypatch.setitem(sys.modules, "langgraph.graph", None)
    monkeypatch.delitem(sys.modules, "docsearch.graph", raising=False)
    module = importlib.import_module("docsearch.graph")
    assert hasattr(module, "ask_graph")


def test_ask_graph_without_langgraph_raises_hint(monkeypatch):
    from docsearch.graph import ask_graph

    monkeypatch.setitem(sys.modules, "langgraph", None)
    monkeypatch.setitem(sys.modules, "langgraph.graph", None)
    with pytest.raises(ValueError, match="install langgraph: uv pip install langgraph"):
        ask_graph("q", Index(_results()), lambda p: ModelAnswer("[1] text", 0.0, 0.0))


def test_ask_graph_equals_ask(langgraph):
    from docsearch.graph import ask_graph

    runner = lambda p: ModelAnswer("[1] text", 0.25, 1.5)  # noqa: E731
    index = Index(_results())
    got = ask_graph("alpha?", index, runner)
    assert got == ask("alpha?", index, runner)
    assert got.sources == [_results()[0]] and got.cost_usd == 0.25 and not got.refused


def test_ask_graph_refusal_from_model(langgraph):
    from docsearch.graph import ask_graph

    reply = ask_graph("q", Index(_results()), lambda p: ModelAnswer("NO_ANSWER: Nie wiem.", 0.1, 0.2))
    assert reply.refused and reply.answer == "Nie wiem." and reply.sources == []


def test_ask_graph_no_results_never_calls_runner(langgraph):
    from docsearch.graph import ask_graph

    def boom(prompt):
        raise AssertionError("runner must not be called")

    reply = ask_graph("q", Index([]), boom)
    assert reply.refused and reply.answer == REFUSAL and reply.sources == []
