import json

from docsearch.retrieval import Retriever

DEFAULT_PROTOCOL = "2024-11-05"

TOOL = {
    "name": "search_docs",
    "description": "Search the indexed documents (Markdown and PDF) and return the best matching "
    "fragments with file path, headings and text. In PDF files a heading of the form "
    "'Page N' gives the page.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "What to look for."},
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 10,
                "description": "Number of fragments (default 5).",
            },
        },
        "required": ["query"],
    },
}

REFRESH_TOOL = {
    "name": "refresh_docs",
    "description": "Re-read the indexed folder after files were added, changed or deleted, "
    "and report what changed.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "force": {
                "type": "boolean",
                "description": "Read and hash every file, even when size and modification time "
                "did not change (default false).",
            },
        },
    },
}


def _ok(id_, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": id_, "result": result}


def _error(id_, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def _tool_result(text: str, is_error: bool = False) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def _call_search(arguments, index: Retriever) -> dict:
    if not isinstance(arguments, dict):
        return _tool_result("arguments must be an object", True)
    query = arguments.get("query")
    if not isinstance(query, str) or not query.strip():
        return _tool_result("query must be a non-empty string", True)
    limit = arguments.get("limit", 5)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10:
        return _tool_result("limit must be an integer from 1 to 10", True)
    results = index.search(query, limit)
    if not results:
        return _tool_result("No fragments found.")
    parts = []
    for n, r in enumerate(results, 1):
        c = r.chunk
        parts.append(f"{n}. {c.doc_path}\nHeading: {' > '.join(c.headings)}\n{c.text}")
    return _tool_result("\n\n".join(parts))


def _call_refresh(refresh, arguments) -> dict:
    force = arguments.get("force", False) if isinstance(arguments, dict) else False
    if not isinstance(force, bool):
        return _tool_result("force must be true or false", True)
    try:
        r = refresh(force=True) if force else refresh()
    except Exception as e:
        return _tool_result(f"refresh failed: {e}", True)
    lines = [
        f"added {len(r.added)} changed {len(r.changed)} removed {len(r.removed)} "
        f"embedded {r.embedded} reused {r.reused}"
    ]
    lines += [f"+ {p}" for p in r.added]
    lines += [f"~ {p}" for p in r.changed]
    lines += [f"- {p}" for p in r.removed]
    return _tool_result("\n".join(lines))


def handle_message(message: dict, index: Retriever, refresh=None) -> dict | None:
    if not isinstance(message, dict):
        return _error(None, -32600, "Invalid Request")
    if "id" not in message:
        return None
    id_ = message["id"]
    method = message.get("method")
    params = message.get("params")
    if not isinstance(params, dict):
        params = {}
    if method == "initialize":
        return _ok(
            id_,
            {
                "protocolVersion": params.get("protocolVersion") or DEFAULT_PROTOCOL,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "docsearch", "version": "0.1.0"},
            },
        )
    if method == "ping":
        return _ok(id_, {})
    if method == "tools/list":
        return _ok(id_, {"tools": [TOOL] if refresh is None else [TOOL, REFRESH_TOOL]})
    if method == "tools/call":
        if params.get("name") == "refresh_docs" and refresh is not None:
            return _ok(id_, _call_refresh(refresh, params.get("arguments", {})))
        if params.get("name") != "search_docs":
            return _ok(id_, _tool_result("unknown tool", True))
        return _ok(id_, _call_search(params.get("arguments", {}), index))
    return _error(id_, -32601, "Method not found")


def serve(index: Retriever, stdin, stdout, refresh=None) -> None:
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            response = _error(None, -32700, "Parse error")
        else:
            response = handle_message(message, index, refresh)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()
