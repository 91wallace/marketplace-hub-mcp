"""End-to-end tests for the Gradio native MCP server (SSE + schema)."""
from __future__ import annotations

import ast
import json

import pytest
import requests
from mcp import ClientSession
from mcp.client.sse import sse_client

import app as gradio_app

EXPECTED_TOOLS = {
    "list_marketplaces",
    "list_orders",
    "get_sales_summary",
    "get_inventory",
}


@pytest.fixture(scope="module")
def gradio_mcp_url():
    _, local_url, _ = gradio_app.demo.launch(
        server_name="127.0.0.1",
        mcp_server=True,
        prevent_thread_lock=True,
        quiet=True,
    )
    try:
        yield local_url.rstrip("/")
    finally:
        gradio_app.demo.close()


def test_gradio_mcp_schema_endpoint(gradio_mcp_url: str) -> None:
    response = requests.get(f"{gradio_mcp_url}/gradio_api/mcp/schema", timeout=10)
    assert response.status_code == 200
    schema = response.json()
    assert isinstance(schema, list)
    names = {item["name"] for item in schema if isinstance(item, dict) and "name" in item}
    assert EXPECTED_TOOLS.issubset(names)
    for item in schema:
        if item.get("name") in EXPECTED_TOOLS:
            assert item.get("description")
            assert "inputSchema" in item


def _parse_tool_payload(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return ast.literal_eval(text)


@pytest.mark.anyio
async def test_gradio_mcp_sse_end_to_end(gradio_mcp_url: str) -> None:
    async with sse_client(f"{gradio_mcp_url}/gradio_api/mcp/sse") as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools_result = await session.list_tools()
            tool_names = {tool.name for tool in tools_result.tools}
            assert EXPECTED_TOOLS.issubset(tool_names)

            marketplaces_res = await session.call_tool("list_marketplaces", {})
            marketplaces_data = _parse_tool_payload(marketplaces_res.content[0].text)
            assert marketplaces_data["mode"] == "demo"
            assert marketplaces_data["banner"] == "[MODO DEMO]"

            sales_res = await session.call_tool(
                "get_sales_summary",
                {"start_date": "2026-01-01", "end_date": "2026-01-31"},
            )
            sales_data = _parse_tool_payload(sales_res.content[0].text)
            assert sales_data["mode"] == "demo"
            assert sales_data["banner"] == "[MODO DEMO]"
            assert "summary" in sales_data

            orders_res = await session.call_tool("list_orders", {"limit": 5})
            orders_data = _parse_tool_payload(orders_res.content[0].text)
            assert orders_data["mode"] == "demo"
            assert "orders" in orders_data

            inv_res = await session.call_tool("get_inventory", {"limit": 5})
            inv_data = _parse_tool_payload(inv_res.content[0].text)
            assert inv_data["mode"] == "demo"
            assert "inventory" in inv_data
