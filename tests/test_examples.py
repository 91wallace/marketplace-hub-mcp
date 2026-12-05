"""Structural validation tests for Tiny Agents example configuration."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TINY_AGENT_DIR = ROOT / "examples" / "tiny_agent"


def test_tiny_agent_config_structure() -> None:
    config_path = TINY_AGENT_DIR / "agent.json"
    assert config_path.is_file()
    data = json.loads(config_path.read_text(encoding="utf-8"))

    assert isinstance(data.get("endpointUrl"), str) and data["endpointUrl"].startswith("http")
    assert isinstance(data.get("model"), str) and data["model"]
    servers = data.get("servers")
    assert isinstance(servers, list) and len(servers) == 1

    server = servers[0]
    assert server["name"] == "marketplace-hub-mcp"
    assert server["type"] == "sse"
    assert server["url"].endswith("/gradio_api/mcp/sse")

    raw_lower = config_path.read_text(encoding="utf-8").lower()
    assert "desktop-commander" not in raw_lower
    assert "filesystem" not in raw_lower


def test_tiny_agent_prompt_mentions_all_tools() -> None:
    prompt_path = TINY_AGENT_DIR / "PROMPT.md"
    assert prompt_path.is_file()
    content = prompt_path.read_text(encoding="utf-8")
    for tool_name in ("list_marketplaces", "list_orders", "get_sales_summary", "get_inventory"):
        assert tool_name in content
