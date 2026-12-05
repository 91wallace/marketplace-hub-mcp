"""Synthetic regression checks for pagination, safety and LIVE transport."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
from unittest.mock import Mock, patch

from marketplace_hub_mcp.core import ProviderError, configure, create_server
from marketplace_hub_mcp.live import ShopeeProvider, TikTokProvider


def tool(name, **kwargs):
    server = create_server(force_demo=True)
    return server._tool_manager._tools[name].fn(**kwargs)


def test_multichannel_pages_and_sales_consistency():
    cursor = None
    orders = []
    while True:
        page = tool("list_orders", cursor=cursor, limit=2)
        assert page["mode"] == "demo"
        orders += page["orders"]
        cursor = page["next_cursor"]
        if not cursor: break
    assert len(orders) == 6
    summary = tool("get_sales_summary")
    expected = sum(float(o["amount"]) for o in orders if o["status"] in ("paid", "completed"))
    assert sum(float(x["estimated_sales"]) for x in summary["consolidated"]) == expected
    assert summary["consolidated"][0]["order_count"] == 3


def test_invalid_inputs_and_readonly_annotations():
    assert "invalid cursor" in tool("list_orders", cursor="broken")["error"]
    assert "YYYY-MM-DD" in tool("list_orders", start_date="2026-02-30")["error"]
    assert "limit" in tool("get_inventory", limit=0)["error"]
    server = create_server(force_demo=True)
    assert all(t.annotations.readOnlyHint for t in server._tool_manager._tools.values())


def test_demo_blocks_network():
    with patch("socket.socket.connect", side_effect=AssertionError("network used")):
        assert tool("list_orders")["orders"]
        assert tool("get_inventory")["inventory"]
        assert tool("get_sales_summary")["summary"]


def test_two_live_channels_configurable():
    env = {"DEMO_MODE":"false", "LIVE_CHANNEL":"shopee,tiktok_shop",
           "SHOPEE_PARTNER_ID":"fake", "SHOPEE_PARTNER_KEY":"fake", "SHOPEE_SHOP_ID":"fake", "SHOPEE_ACCESS_TOKEN":"fake",
           "TIKTOK_APP_KEY":"fake", "TIKTOK_APP_SECRET":"fake", "TIKTOK_SHOP_CIPHER":"fake", "TIKTOK_ACCESS_TOKEN":"fake"}
    with patch.dict(os.environ, env, clear=True):
        mode, providers = configure()
        assert mode == "live" and set(providers) == {"shopee", "tiktok_shop"}


def test_tiktok_signed_body_equals_sent_body():
    env = {"TIKTOK_APP_KEY":"fake", "TIKTOK_APP_SECRET":"fake", "TIKTOK_SHOP_CIPHER":"fake", "TIKTOK_ACCESS_TOKEN":"fake"}
    response = Mock(ok=True, status_code=200)
    response.json.return_value = {"code":0, "data":{"orders":[]}}
    with patch.dict(os.environ, env, clear=True), patch("requests.request", return_value=response) as request:
        TikTokProvider("tiktok_shop").orders(None, None, None, 2)
    kwargs = request.call_args.kwargs
    assert kwargs["allow_redirects"] is False
    body = kwargs["data"].decode()
    params = {k:v for k,v in kwargs["params"].items() if k != "sign"}
    base = "/order/202309/orders/search" + "".join(k + str(v) for k,v in sorted(params.items())) + body
    expected = hmac.new(b"fake", ("fake" + base + "fake").encode(), hashlib.sha256).hexdigest()
    assert kwargs["params"]["sign"] == expected


def test_shopee_inventory_models_and_unknown_stock():
    env = {"SHOPEE_PARTNER_ID":"fake", "SHOPEE_PARTNER_KEY":"fake", "SHOPEE_SHOP_ID":"fake", "SHOPEE_ACCESS_TOKEN":"fake"}
    responses = [
        {"response":{"item":[{"item_id":111}],"has_next_page":False}},
        {"response":{"model":[{"model_id":222,"model_sku":"SYNTH-A","seller_stock":[{"location_id":"W1","stock":0}]},
                               {"model_id":223,"model_sku":"SYNTH-B","seller_stock":[]}]}}
    ]
    with patch.dict(os.environ, env, clear=True):
        provider = ShopeeProvider("shopee")
        with patch.object(provider, "_request", side_effect=responses):
            rows = provider.inventory(None, None, 10)["items"]
    assert rows[0]["quantity"] == 0
    assert rows[1]["quantity"] is None


def test_client_configuration_examples():
    root = Path(__file__).resolve().parents[1]
    for name in ("claude_desktop.json", "cursor.json"):
        config = json.loads((root / "examples" / name).read_text(encoding="utf-8"))
        server = config["mcpServers"]["marketplace-hub-mcp"]
        assert server["args"] == ["-m", "marketplace_hub_mcp"]
        assert server["env"] == {"DEMO_MODE": "true"}


def test_shopee_order_windows_and_missing_amount():
    env = {"SHOPEE_PARTNER_ID":"fake", "SHOPEE_PARTNER_KEY":"fake", "SHOPEE_SHOP_ID":"fake", "SHOPEE_ACCESS_TOKEN":"fake"}
    first = {"response":{"order_list":[{"order_sn":"SYNTH-1","order_status":"COMPLETED","create_time":1767225600}],"more":False}}
    detail = {"response":{"order_list":[{"order_sn":"SYNTH-1","order_status":"COMPLETED"}]}}
    second = {"response":{"order_list":[],"more":False}}
    with patch.dict(os.environ, env, clear=True):
        provider = ShopeeProvider("shopee")
        with patch.object(provider, "_request", side_effect=[first, detail, second]) as request:
            page = provider.orders("2026-01-01", "2026-01-20", None, 10)
            assert page["items"][0]["amount"] is None
            assert page["next_cursor"]
            assert provider.orders("2026-01-01", "2026-01-20", page["next_cursor"], 10)["next_cursor"] is None
            assert request.call_args_list[0].args[2]["time_to"] - request.call_args_list[0].args[2]["time_from"] < 15*86400


def test_live_redirect_and_incomplete_response():
    env = {"TIKTOK_APP_KEY":"fake", "TIKTOK_APP_SECRET":"fake", "TIKTOK_SHOP_CIPHER":"fake", "TIKTOK_ACCESS_TOKEN":"fake"}
    with patch.dict(os.environ, env, clear=True):
        provider = TikTokProvider("tiktok_shop")
        redirected = Mock(status_code=302)
        with patch("requests.request", return_value=redirected):
            try: provider.orders(None, None, None, 10)
            except ProviderError as exc: assert "redirect rejected" in str(exc)
            else: assert False
        with patch.object(provider, "_request", return_value={"data":{}}):
            try: provider.orders(None, None, None, 10)
            except ProviderError as exc: assert "incomplete" in str(exc)
            else: assert False


def test_duplicate_and_incomplete_provider_pages_are_errors():
    class BadProvider:
        channel = "shopee"
        def orders(self, start, end, cursor, limit):
            row = {"channel":"shopee", "id":"SYNTH-1", "status":"paid", "date":"2026-01-01", "currency":"BRL", "amount":"5.00"}
            return {"items":[row,row], "next_cursor":None}
        def inventory(self, sku, cursor, limit):
            return {"items":[{"channel":"shopee", "sku":"SYNTH-1"}]}
    with patch("marketplace_hub_mcp.core.configure", return_value=("demo", {"shopee":BadProvider()})):
        server = create_server()
        assert "duplicate" in server._tool_manager._tools["list_orders"].fn()["error"]
        assert "incomplete" in server._tool_manager._tools["get_inventory"].fn()["error"]


def test_shopee_inventory_paginates_variations():
    env = {"SHOPEE_PARTNER_ID":"fake", "SHOPEE_PARTNER_KEY":"fake", "SHOPEE_SHOP_ID":"fake", "SHOPEE_ACCESS_TOKEN":"fake"}
    listed = {"response":{"item":[{"item_id":111}],"has_next_page":False}}
    models = {"response":{"model":[{"model_id":1,"model_sku":"A","seller_stock":[{"stock":0}]},
                                  {"model_id":2,"model_sku":"B","seller_stock":[{"stock":3}]}]}}
    with patch.dict(os.environ, env, clear=True):
        provider = ShopeeProvider("shopee")
        with patch.object(provider, "_request", side_effect=[listed,models,listed,models]):
            first = provider.inventory(None, None, 1)
            second = provider.inventory(None, first["next_cursor"], 1)
    assert [x["sku"] for x in first["items"] + second["items"]] == ["A","B"]
    assert second["next_cursor"] is None


def test_tiktok_inventory_paginates_variations():
    env = {"TIKTOK_APP_KEY":"fake", "TIKTOK_APP_SECRET":"fake", "TIKTOK_SHOP_CIPHER":"fake", "TIKTOK_ACCESS_TOKEN":"fake"}
    response = {"data":{"products":[{"skus":[{"id":"A","inventory":[{"quantity":0}]},
                                               {"id":"B","inventory":[{"quantity":2}]}]}]}}
    with patch.dict(os.environ, env, clear=True):
        provider = TikTokProvider("tiktok_shop")
        with patch.object(provider, "_request", return_value=response):
            first = provider.inventory(None, None, 1)
            second = provider.inventory(None, first["next_cursor"], 1)
    assert [x["sku"] for x in first["items"] + second["items"]] == ["A","B"]
    assert second["next_cursor"] is None


def test_missing_money_is_unknown_in_summary():
    class MissingMoney:
        channel = "shopee"
        def orders(self, start, end, cursor, limit):
            return {"items":[{"channel":"shopee","id":"SYNTH-1","status":"paid","date":"2026-01-01","currency":"BRL","amount":None}],"next_cursor":None}
        def inventory(self, sku, cursor, limit):
            return {"items":[],"next_cursor":None}
    with patch("marketplace_hub_mcp.core.configure", return_value=("demo",{"shopee":MissingMoney()})):
        server = create_server()
        summary = server._tool_manager._tools["get_sales_summary"].fn()
    assert summary["summary"] == []
    assert summary["excluded_unknown_amount"] == 1
