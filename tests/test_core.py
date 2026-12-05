import os
from unittest.mock import patch

from marketplace_hub_mcp.core import configure, create_server
from marketplace_hub_mcp.demo import DemoProvider


def test_demo_pagination_and_summary():
    p = DemoProvider("shopee")
    first = p.orders(None, None, None, 1)
    assert first["next_cursor"] == "1"
    assert p.orders(None, None, first["next_cursor"], 1)["items"][0]["status"] == "cancelled"
    assert p.inventory("DEMO-RED", None, 10)["items"][0]["quantity"] == 0
    assert p.inventory("DEMO-BLUE", None, 10)["items"][0]["quantity"] is None

def test_mode_isolation_and_missing_configuration():
    with patch.dict(os.environ, {}, clear=True):
        mode, providers = configure()
        assert mode == "demo" and len(providers) == 2
    with patch.dict(os.environ, {"DEMO_MODE":"false", "LIVE_CHANNEL":"shopee"}, clear=True):
        try: configure()
        except ValueError as e: assert "SHOPEE_PARTNER_ID" in str(e)
        else: assert False
    with patch.dict(os.environ, {"DEMO_MODE":"false", "LIVE_CHANNEL":"shopee", "SHOPEE_PARTNER_ID":"fake", "SHOPEE_PARTNER_KEY":"fake", "SHOPEE_SHOP_ID":"fake", "SHOPEE_ACCESS_TOKEN":"fake"}, clear=True):
        mode, providers = configure()
        assert mode == "live" and list(providers) == ["shopee"]
        mode, providers = configure(force_demo=True)
        assert mode == "demo" and len(providers) == 2

def test_four_tools_registered():
    with patch.dict(os.environ, {}, clear=True):
        server = create_server()
        assert set(server._tool_manager._tools) == {"list_marketplaces", "list_orders", "get_sales_summary", "get_inventory"}

def test_live_auth_error_is_sanitized():
    from unittest.mock import Mock

    from marketplace_hub_mcp.core import ProviderError
    from marketplace_hub_mcp.live import LiveProvider
    env = {"SHOPEE_PARTNER_ID":"fake", "SHOPEE_PARTNER_KEY":"fake", "SHOPEE_SHOP_ID":"fake", "SHOPEE_ACCESS_TOKEN":"fake"}
    with patch.dict(os.environ, env, clear=True), patch("requests.request", return_value=Mock(status_code=401)):
        p = LiveProvider("shopee")
        try: p.orders(None, None, None, 2)
        except ProviderError as e:
            assert "authentication failed" in str(e)
            assert "fake" not in str(e)
        else: assert False

def test_prompts_registered():
    mcp = create_server(force_demo=True)
    prompts = mcp._prompt_manager._prompts
    assert "sales_analysis_prompt" in prompts
    assert "inventory_audit_prompt" in prompts
    sales_text = prompts["sales_analysis_prompt"].fn("shopee", "2026-01-01", "2026-01-31")
    inv_text = prompts["inventory_audit_prompt"].fn("tiktok_shop", "SKU-1")
    assert "get_sales_summary" in sales_text and "list_orders" in sales_text
    assert "get_inventory" in inv_text and "list_marketplaces" in inv_text
