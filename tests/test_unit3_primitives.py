"""Unit 3 tests: Prompts, Resources, 3-primitive workflow, large pagination, and event demo."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from examples.event_workflow_demo import (
    EventStore,
    SyntheticEvent,
    create_event_demo_server,
)
from marketplace_hub_mcp.core import create_server

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_PROMPTS = {
    "sales_analysis_prompt",
    "inventory_audit_prompt",
    "daily_sales_report",
    "inventory_review",
    "pending_orders_review",
    "marketplace_comparison",
}

EXPECTED_RESOURCES = {
    "marketplace://channels",
    "marketplace://capabilities",
    "marketplace://policies",
}


@pytest.mark.anyio
async def test_fastmcp_prompts_and_resources() -> None:
    mcp = create_server(force_demo=True)

    prompts = await mcp.list_prompts()
    prompt_names = {p.name for p in prompts}
    assert EXPECTED_PROMPTS.issubset(prompt_names)

    for name in EXPECTED_PROMPTS:
        res = await mcp.get_prompt(name, {})
        assert res.messages
        assert res.messages[0].content.text

    resources = await mcp.list_resources()
    resource_uris = {str(r.uri) for r in resources}
    assert EXPECTED_RESOURCES.issubset(resource_uris)

    for uri in EXPECTED_RESOURCES:
        contents = await mcp.read_resource(uri)
        assert contents
        data = json.loads(contents[0].content)
        assert isinstance(data, dict)


@pytest.mark.anyio
async def test_three_primitive_workflow() -> None:
    mcp = create_server(force_demo=True)

    # 1. Resource: read policies
    policies_raw = await mcp.read_resource("marketplace://policies")
    policies = json.loads(policies_raw[0].content)
    assert policies["public_deployment_mode"] == "DEMO_ONLY"
    assert policies["read_only"] is True

    # 2. Prompt: get daily_sales_report
    prompt_res = await mcp.get_prompt("daily_sales_report", {"report_date": "2026-01-15"})
    assert "2026-01-15" in prompt_res.messages[0].content.text

    # 3. Tools: list_marketplaces + get_sales_summary + list_orders
    tools = {name: tool.fn for name, tool in mcp._tool_manager._tools.items()}
    mkts = tools["list_marketplaces"]()
    assert mkts["mode"] == "demo"
    summary = tools["get_sales_summary"](None, "2026-01-01", "2026-01-31")
    assert summary["mode"] == "demo"
    orders = tools["list_orders"](None, "2026-01-01", "2026-01-31", None, 10)
    assert len(orders["orders"]) <= 10


def test_large_synthetic_pagination(monkeypatch: pytest.MonkeyPatch) -> None:
    mcp = create_server(force_demo=True)
    tools = {name: tool.fn for name, tool in mcp._tool_manager._tools.items()}

    # Monkeypatch DemoProvider.orders to return 250 synthetic orders across pages
    from marketplace_hub_mcp.demo import DemoProvider

    total_orders = 250

    def fake_orders(self, start, end, cursor, limit):
        offset = int(cursor) if cursor else 0
        slice_end = min(offset + limit, total_orders)
        items = [
            {
                "channel": self.channel,
                "id": f"{self.channel}-ord-{i}",
                "status": "paid",
                "date": "2026-01-10",
                "amount": "10.00",
                "currency": "BRL",
            }
            for i in range(offset, slice_end)
        ]
        next_c = str(slice_end) if slice_end < total_orders else None
        return {"items": items, "next_cursor": next_c}

    monkeypatch.setattr(DemoProvider, "orders", fake_orders)

    collected = []
    cursor = None
    pages = 0
    while True:
        res = tools["list_orders"]("shopee", "2026-01-01", "2026-01-31", cursor, 50)
        assert len(res["orders"]) <= 50
        collected.extend(res["orders"])
        pages += 1
        cursor = res["next_cursor"]
        if not cursor:
            break

    assert pages == 5
    assert len(collected) == total_orders

    summary = tools["get_sales_summary"]("shopee", "2026-01-01", "2026-01-31")
    assert summary["summary"][0]["order_count"] == total_orders
    assert summary["summary"][0]["estimated_sales"] == "2500.00"


@pytest.mark.anyio
async def test_event_workflow_demo() -> None:
    store = EventStore(max_events=10)
    store.ingest(SyntheticEvent("evt-1", "inventory.low_stock", "shopee", "SKU-01 stock=2", "warning"))
    mcp = create_event_demo_server(store)

    tools = {name: tool.fn for name, tool in mcp._tool_manager._tools.items()}
    events_res = tools["list_recent_events"](limit=5)
    assert events_res["mode"] == "demo"
    assert len(events_res["events"]) == 1

    prompt_res = await mcp.get_prompt("event_alert_prompt", {"event_type": "inventory.low_stock"})
    assert "inventory.low_stock" in prompt_res.messages[0].content.text

    alert = store.dispatch_simulated_alert("Low stock", "SKU-01 on shopee has 2 units")
    assert alert["status"] == "delivered"
    assert len(store.delivered_alerts) == 1


def test_mcp_client_json_configs() -> None:
    for filename in ("mcp.json", "config.json"):
        path = ROOT / "examples" / filename
        assert path.is_file()
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        assert "mcpServers" in data
        assert "mcp-remote" in raw
        assert "/gradio_api/mcp/sse" in raw
