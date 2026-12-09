from typing import TypedDict

from docsearch.ask import (
    REFUSAL,
    ModelAnswer,
    Reply,
    Runner,
    build_prompt,
    cited_numbers,
    split_refusal,
)
from docsearch.bm25 import Result
from docsearch.retrieval import Retriever

INSTALL_HINT = "install langgraph: uv pip install langgraph"


class State(TypedDict, total=False):
    question: str
    results: list[Result]
    model: ModelAnswer
    reply: Reply


def build_graph(
    index: Retriever,
    runner: Runner,
    limit: int = 5,
    max_chars: int | None = None,
    prompt_style: str = "classic",
):
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as e:
        raise ValueError(INSTALL_HINT) from e

    def retrieve(state: State) -> dict:
        return {"results": index.search(state["question"], limit)}

    def answer(state: State) -> dict:
        return {"model": runner(build_prompt(state["question"], state["results"], max_chars, prompt_style))}

    def finish(state: State) -> dict:
        if "model" not in state:  # no results: no model call, like `ask`
            return {"reply": Reply(REFUSAL, [], 0.0, 0.0, True)}
        results, model = state["results"], state["model"]
        refused, text = split_refusal(model.text)
        sources = [] if refused else [results[n - 1] for n in cited_numbers(text, len(results))]
        return {"reply": Reply(text, sources, model.cost_usd, model.seconds, refused)}

    def route(state: State) -> str:
        return "answer" if state["results"] else "finish"

    graph = StateGraph(State)
    graph.add_node("retrieve", retrieve)
    graph.add_node("answer", answer)
    graph.add_node("finish", finish)
    graph.add_edge(START, "retrieve")
    graph.add_conditional_edges("retrieve", route, {"answer": "answer", "finish": "finish"})
    graph.add_edge("answer", "finish")
    graph.add_edge("finish", END)
    return graph.compile()


def ask_graph(
    question: str,
    index: Retriever,
    runner: Runner,
    limit: int = 5,
    max_chars: int | None = None,
    prompt_style: str = "classic",
) -> Reply:
    return build_graph(index, runner, limit, max_chars, prompt_style).invoke({"question": question})["reply"]
