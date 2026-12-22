"""The MCP server through a real in-memory client."""

import asyncio
from typing import Any

from mcp import Client

from contract_intel.agent.toolbox import ContractToolbox
from contract_intel.mcp_server import build_server
from tests.agent_fakes import CORPUS, register, retrieve


def call(name: str, arguments: dict[str, Any]) -> Any:
    server = build_server(
        lambda: ContractToolbox(CORPUS, retrieve, register(), sorted(CORPUS), portfolio=True)
    )

    async def run() -> Any:
        async with Client(server) as client:
            if name == "tools":
                return await client.list_tools()
            return await client.call_tool(name, arguments)

    return asyncio.run(run())


def text(result: Any) -> str:
    return " ".join(c.text for c in result.content)


def test_every_tool_is_offered_with_a_description() -> None:
    tools = call("tools", {}).tools
    assert {t.name for t in tools} == {
        "list_contracts", "search_clauses", "read_clause", "lookup_definition",
        "follow_references", "query_register", "check_quote",
    }  # fmt: skip
    assert all(t.description for t in tools)


def test_tools_work_and_calls_do_not_share_state() -> None:
    for _ in range(2):  # a shared toolbox would hide the clause the second time
        assert "sixty (60) days" in text(call("search_clauses", {"query": "sixty payable"}))
    assert "true" in text(call("check_quote", {"clause_id": "C001:2", "quote": "thirty (30) days"}))
    assert "false" in text(call("check_quote", {"clause_id": "C001:2", "quote": "forty days"}))


def test_a_bad_request_is_a_tool_error_with_a_reason() -> None:
    result = call("read_clause", {"clause_id": "C007:1"})
    assert result.is_error and "not part of this request" in text(result)
