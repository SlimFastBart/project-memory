import asyncio
import sys

import pytest

pytest.importorskip("mcp")

from mcp import ClientSession, StdioServerParameters  # noqa: E402
from mcp.client.stdio import stdio_client  # noqa: E402


def _text(result) -> str:
    return "\n".join(c.text for c in result.content if getattr(c, "text", None))


async def _session_checks(tmp_path):
    docs = tmp_path / "docs"
    params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m", "docsearch", "mcp", "--live",
            "--state", str(tmp_path / "state"),
            "--retriever", "bm25",
            "--corpus", str(docs),
        ],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            assert init.server_info.name == "docsearch"

            tools = await session.list_tools()
            assert {t.name for t in tools.tools} == {"search_docs", "refresh_docs"}

            found = await session.call_tool("search_docs", {"query": "pineapple"})
            assert not found.is_error
            assert "pineapple" in _text(found).lower()

            (docs / "second.md").write_text("# Second\n\nThe zeppelin hangar is closed.\n")
            await session.call_tool("refresh_docs", {})
            found = await session.call_tool("search_docs", {"query": "zeppelin"})
            assert not found.is_error
            assert "zeppelin" in _text(found).lower()

            empty = await session.call_tool("search_docs", {"query": ""})
            assert empty.is_error is True

            big = await session.call_tool("search_docs", {"query": "pineapple", "limit": 99})
            assert big.is_error is True

            await session.send_ping()


def test_official_sdk_client_against_stdio_server(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "first.md").write_text("# First\n\nPineapple growing needs warm weather.\n")

    async def run():
        await asyncio.wait_for(_session_checks(tmp_path), timeout=60)

    asyncio.run(run())
