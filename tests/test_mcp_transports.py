"""Real MCP session smoke checks over stdio and Streamable HTTP."""
import asyncio
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"list_marketplaces", "list_orders", "get_sales_summary", "get_inventory"}

async def exercise(session):
    await session.initialize()
    discovered = (await session.list_tools()).tools
    found = {t.name for t in discovered}
    assert found == NAMES
    assert all(t.annotations and t.annotations.readOnlyHint for t in discovered)
    for name in NAMES:
        response = await session.call_tool(name, {})
        data = response.structuredContent or json.loads(response.content[0].text)
        assert data["mode"] == "demo"
        assert data["banner"] == "[MODO DEMO]"
    response = await session.call_tool("get_sales_summary", {})
    data = response.structuredContent or json.loads(response.content[0].text)
    assert sum(float(x["estimated_sales"]) for x in data["summary"]) == 130.0

def test_stdio_session():
    async def run():
        params = StdioServerParameters(command=sys.executable, args=["-m", "marketplace_hub_mcp"], env={**os.environ, "DEMO_MODE":"true"})
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session: await exercise(session)
    asyncio.run(run())

def test_http_session_forced_demo():
    asyncio.run(_http_session_forced_demo())

async def _http_session_forced_demo():
    env = {**os.environ, "DEMO_MODE":"false", "LIVE_CHANNEL":"shopee", "SHOPEE_PARTNER_ID":"fake", "SHOPEE_PARTNER_KEY":"fake", "SHOPEE_SHOP_ID":"fake", "SHOPEE_ACCESS_TOKEN":"fake"}
    proc = subprocess.Popen([sys.executable, "space.py"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                with socket.create_connection(("127.0.0.1", 7860), timeout=.2):
                    break
            except OSError:
                await asyncio.sleep(.25)
        else: pytest.fail("HTTP MCP session did not start")
        async with streamablehttp_client("http://127.0.0.1:7860/mcp") as (read, write, _):
            async with ClientSession(read, write) as session:
                await exercise(session)
                async with httpx.AsyncClient(follow_redirects=True, trust_env=False) as http:
                    home = await http.get("http://127.0.0.1:7860/")
                    assert home.status_code == 200
                    assert "Marketplace Hub MCP" in home.text
                    rejected = await http.get("http://127.0.0.1:7860/mcp", headers={"Host": "untrusted.example"})
                    assert rejected.status_code == 421
                    bad_origin = await http.get("http://127.0.0.1:7860/mcp", headers={"Origin": "https://untrusted.example"})
                    assert bad_origin.status_code == 403
    finally:
        proc.terminate()
        proc.wait(timeout=5)
