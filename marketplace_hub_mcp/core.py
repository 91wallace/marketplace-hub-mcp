"""Provider contracts, validation and safe MCP tools."""
from __future__ import annotations

import base64
import json
import os
from datetime import date
from decimal import Decimal
from typing import Callable, Protocol

from dotenv import load_dotenv

from .schemas import Inventory, Order, Page


class ProviderError(Exception):
    """Safe provider error without raw responses."""

class Provider(Protocol):
    channel: str
    def orders(self, start: str | None, end: str | None, cursor: str | None, limit: int) -> dict: ...
    def inventory(self, sku: str | None, cursor: str | None, limit: int) -> dict: ...

_registry: dict[str, tuple[Callable, Callable, tuple[str, ...]]] = {}

def register_provider(channel: str, demo: Callable, live: Callable, required: tuple[str, ...]) -> None:
    """Register a marketplace without editing tool logic."""
    if not channel or channel in _registry: raise ValueError("channel already registered or empty")
    _registry[channel] = (demo, live, required)

def _ensure_registry() -> None:
    if _registry: return
    from .demo import DemoProvider
    from .live import ShopeeProvider, TikTokProvider
    register_provider("shopee", DemoProvider, ShopeeProvider,
        ("SHOPEE_PARTNER_ID", "SHOPEE_PARTNER_KEY", "SHOPEE_SHOP_ID", "SHOPEE_ACCESS_TOKEN"))
    register_provider("tiktok_shop", DemoProvider, TikTokProvider,
        ("TIKTOK_APP_KEY", "TIKTOK_APP_SECRET", "TIKTOK_SHOP_CIPHER", "TIKTOK_ACCESS_TOKEN"))

def encode_cursor(channel: str, inner: str | None) -> str:
    return base64.urlsafe_b64encode(json.dumps({"v":1,"channel":channel,"cursor":inner}).encode()).decode().rstrip("=")

def decode_cursor(cursor: str, channels: list[str]) -> tuple[str, str | None]:
    try:
        if not cursor or len(cursor) > 4096: raise ValueError()
        value = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
        if value.get("v") != 1 or value.get("channel") not in channels: raise ValueError()
        inner = value.get("cursor")
        if inner is not None and (not isinstance(inner, str) or not inner): raise ValueError()
        return value["channel"], inner
    except (ValueError, TypeError, UnicodeError, KeyError) as exc:
        raise ValueError("invalid cursor; restart pagination") from exc

def validated_page(raw: dict, model: type, channel: str) -> Page:
    try:
        page = Page.model_validate(raw)
        parsed = [model.model_validate(row) for row in page.items]
        keys = [(x.channel, x.id) if isinstance(x, Order) else (x.channel, x.sku, x.warehouse) for x in parsed]
        if any(x.channel != channel for x in parsed) or len(keys) != len(set(keys)): raise ValueError()
        page.items = [x.model_dump(mode="json") for x in parsed]
        return page
    except Exception as exc: raise ProviderError(f"{channel} returned an incomplete or duplicate page") from exc

def validate_date(value: str | None, name: str) -> None:
    if value is not None:
        if not isinstance(value, str) or len(value) != 10: raise ValueError(f"{name} must be YYYY-MM-DD")
        try:
            if date.fromisoformat(value).isoformat() != value: raise ValueError()
        except ValueError as exc: raise ValueError(f"{name} must be YYYY-MM-DD") from exc

def validate_limit(limit: int) -> None:
    if type(limit) is not int or not 1 <= limit <= 100: raise ValueError("limit must be an integer from 1 to 100")

def configure(force_demo: bool = False) -> tuple[str, dict[str, Provider]]:
    _ensure_registry()
    if force_demo: return "demo", {c: spec[0](c) for c, spec in _registry.items()}
    load_dotenv(override=False)
    mode = os.getenv("DEMO_MODE", "").lower()
    configured = any(os.getenv(key) for _, _, required in _registry.values() for key in required)
    if mode == "true" or (not mode and not configured and not os.getenv("LIVE_CHANNEL")):
        return "demo", {c: spec[0](c) for c, spec in _registry.items()}
    if mode != "false": raise ValueError("Set DEMO_MODE=false for LIVE or DEMO_MODE=true for DEMO")
    channels = [c.strip() for c in os.getenv("LIVE_CHANNEL", "").split(",") if c.strip()]
    if not channels or len(channels) != len(set(channels)) or any(c not in _registry for c in channels):
        raise ValueError("LIVE_CHANNEL must list registered channels once, separated by commas")
    missing = [key for c in channels for key in _registry[c][2] if not os.getenv(key) or os.getenv(key, "").startswith("<")]
    if missing: raise ValueError("Missing LIVE variables: " + ", ".join(missing))
    return "live", {c: _registry[c][1](c) for c in channels}

def create_server(force_demo: bool = False):
    """Build an MCP server; force_demo is mandatory for public deployment."""
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations
    mode, providers = configure(force_demo)
    mcp = FastMCP("marketplace-hub-mcp", **({"host": "0.0.0.0", "port": 7860} if force_demo else {}))
    annotations = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

    def selected(channel: str | None) -> list[Provider]:
        if channel and channel not in providers: raise ValueError("channel unavailable; call list_marketplaces")
        return [providers[channel]] if channel else list(providers.values())

    def safe(call):
        try: return call()
        except (ValueError, ProviderError) as exc: return {"mode": mode, "status": "error", "error": str(exc), **({"banner": "[MODO DEMO]"} if mode == "demo" else {})}

    def result(data: dict) -> dict:
        return {"mode": mode, **({"banner": "[MODO DEMO]"} if mode == "demo" else {}), **data}

    @mcp.tool(annotations=annotations)
    def list_marketplaces() -> dict:
        """List available channels, capabilities and effective mode."""
        return result({"marketplaces": [{"channel": c, "capabilities": ["orders", "sales_summary", "inventory"]} for c in providers]})

    @mcp.tool(annotations=annotations)
    def list_orders(channel: str | None = None, start_date: str | None = None, end_date: str | None = None, cursor: str | None = None, limit: int = 20) -> dict:
        """List minimal orders. Dates are inclusive YYYY-MM-DD; cursor is opaque; limit 1..100."""
        def run():
            validate_limit(limit); validate_date(start_date, "start_date"); validate_date(end_date, "end_date")
            if start_date and end_date and start_date > end_date: raise ValueError("start_date must precede end_date")
            selected(channel)
            channels = [channel] if channel else list(providers)
            current, inner = decode_cursor(cursor, channels) if cursor else (channels[0], None)
            remaining, rows, next_cursor = limit, [], None
            while current and remaining:
                page = validated_page(providers[current].orders(start_date, end_date, inner, remaining), Order, current)
                if len(page.items) > remaining: raise ProviderError("provider exceeded page limit")
                rows.extend(page.items); remaining -= len(page.items)
                if page.next_cursor:
                    if page.next_cursor == inner or not page.items: raise ProviderError("provider pagination did not advance")
                    next_cursor = encode_cursor(current, page.next_cursor); break
                idx = channels.index(current) + 1
                current = channels[idx] if idx < len(channels) else None
                inner = None
                next_cursor = encode_cursor(current, None) if current else None
            return result({"orders": rows, "next_cursor": next_cursor})
        return safe(run)

    @mcp.tool(annotations=annotations)
    def get_sales_summary(channel: str | None = None, start_date: str | None = None, end_date: str | None = None) -> dict:
        """Estimate gross order sales by channel/currency over all pages; dates inclusive."""
        def run():
            validate_date(start_date, "start_date"); validate_date(end_date, "end_date")
            if start_date and end_date and start_date > end_date: raise ValueError("start_date must precede end_date")
            rows = []; seen_ids = set()
            for p in selected(channel):
                cursor = None; seen = set()
                while True:
                    page = validated_page(p.orders(start_date, end_date, cursor, 100), Order, p.channel)
                    for row in page.items:
                        key = row["channel"], row["id"]
                        if key in seen_ids: raise ProviderError("provider returned duplicate orders")
                        seen_ids.add(key)
                    rows.extend(page.items)
                    cursor = page.next_cursor
                    if not cursor: break
                    if cursor in seen or not page.items: raise ProviderError("provider pagination repeated a cursor")
                    seen.add(cursor)
            totals = {}; unknown = 0
            for o in rows:
                if o["status"] not in ("paid", "completed"): continue
                if o["amount"] is None or o["currency"] is None:
                    unknown += 1; continue
                key = (o["channel"], o["currency"])
                entry = totals.setdefault(key, {"channel": key[0], "currency": key[1], "order_count": 0, "estimated_sales": Decimal("0")})
                entry["order_count"] += 1; entry["estimated_sales"] += Decimal(o["amount"])
            by_currency = {}
            for entry in totals.values():
                c = entry["currency"]
                group = by_currency.setdefault(c, {"currency": c, "order_count": 0, "estimated_sales": Decimal("0")})
                group["order_count"] += entry["order_count"]
                group["estimated_sales"] += entry["estimated_sales"]
            return result({"summary": [{**v, "estimated_sales": str(v["estimated_sales"])} for v in totals.values()],
                "consolidated": [{**v, "estimated_sales": str(v["estimated_sales"])} for v in by_currency.values()],
                "excluded_unknown_amount": unknown,
                "rule": "Sum known totals of paid/completed orders; exclude unpaid, cancelled, refunded and unknown status. Partial refunds are not deducted."})
        return safe(run)

    @mcp.tool(annotations=annotations)
    def get_inventory(channel: str | None = None, sku: str | None = None, cursor: str | None = None, limit: int = 20) -> dict:
        """List stock by channel, SKU and warehouse; None means unknown, zero means zero."""
        def run():
            validate_limit(limit); selected(channel)
            channels = [channel] if channel else list(providers)
            current, inner = decode_cursor(cursor, channels) if cursor else (channels[0], None)
            remaining, rows, next_cursor = limit, [], None
            while current and remaining:
                page = validated_page(providers[current].inventory(sku, inner, remaining), Inventory, current)
                if len(page.items) > remaining: raise ProviderError("provider exceeded page limit")
                rows.extend(page.items); remaining -= len(page.items)
                if page.next_cursor:
                    if page.next_cursor == inner or not page.items: raise ProviderError("provider pagination did not advance")
                    next_cursor = encode_cursor(current, page.next_cursor); break
                idx = channels.index(current) + 1
                current = channels[idx] if idx < len(channels) else None
                inner = None
                next_cursor = encode_cursor(current, None) if current else None
            return result({"inventory": rows, "next_cursor": next_cursor,
                "note": "Channel balances may share physical stock; do not sum across channels."})
        return safe(run)

    @mcp.prompt()
    def sales_analysis_prompt(channel: str | None = None, start_date: str | None = None, end_date: str | None = None) -> str:
        """Guide an AI assistant through a read-only marketplace sales analysis."""
        scope = f"channel={channel or 'all'}, start_date={start_date or 'default'}, end_date={end_date or 'default'}"
        return (
            f"Analyze marketplace sales ({scope}) using read-only MCP tools:\n"
            "1. Call `list_marketplaces` to confirm active channels and mode (DEMO vs LIVE).\n"
            "2. Call `get_sales_summary` with the requested filters to obtain gross paid/completed totals per channel and currency.\n"
            "3. Optionally call `list_orders` to inspect individual order statuses.\n"
            "Rules: keep currencies separate, exclude unpaid/cancelled/refunded/unknown orders, and clearly state DEMO mode if active."
        )

    @mcp.prompt()
    def inventory_audit_prompt(channel: str | None = None, sku: str | None = None) -> str:
        """Guide an AI assistant through a read-only marketplace inventory audit."""
        scope = f"channel={channel or 'all'}, sku={sku or 'all'}"
        return (
            f"Audit marketplace inventory ({scope}) using read-only MCP tools:\n"
            "1. Call `list_marketplaces` to confirm active channels and mode.\n"
            "2. Call `get_inventory` (paginating via `cursor` if `next_cursor` is returned).\n"
            "Rules: distinguish `null` (unknown stock) from `0` (zero stock), and never sum inventory across channels as physical stock may be shared."
        )

    @mcp.prompt()
    def daily_sales_report(channel: str | None = None, report_date: str | None = None) -> str:
        """Generate a structured daily sales report using read-only MCP tools."""
        scope = f"channel={channel or 'all'}, date={report_date or 'latest'}"
        return (
            f"Produce a structured daily sales report ({scope}):\n"
            "1. Read `marketplace://policies` and call `list_marketplaces` to confirm active mode (`demo` vs `live`).\n"
            "2. Call `get_sales_summary` with `start_date` and `end_date` set to the target date.\n"
            "3. Optionally call `list_orders` to inspect individual order statuses.\n"
            "Output: summary table by channel and currency, order count, excluded unknown-amount count, and data limitations."
        )

    @mcp.prompt()
    def inventory_review(channel: str | None = None, sku: str | None = None) -> str:
        """Review stock balances and flag zero or unknown inventory safely."""
        scope = f"channel={channel or 'all'}, sku={sku or 'all'}"
        return (
            f"Perform an inventory review ({scope}):\n"
            "1. Call `list_marketplaces` to verify active channels and mode.\n"
            "2. Call `get_inventory` (following `next_cursor` if present).\n"
            "Output: group by channel, SKU, and warehouse; highlight `0` (out of stock) vs `null` (unknown stock); never sum stock across channels."
        )

    @mcp.prompt()
    def pending_orders_review(channel: str | None = None, start_date: str | None = None, end_date: str | None = None) -> str:
        """Review non-completed or pending orders within a date window."""
        scope = f"channel={channel or 'all'}, start_date={start_date or 'default'}, end_date={end_date or 'default'}"
        return (
            f"Review pending/unpaid orders ({scope}):\n"
            "1. Call `list_marketplaces` to confirm active mode.\n"
            "2. Call `list_orders` with the requested filters and paginate via `cursor`.\n"
            "Output: list orders whose status is not `paid` or `completed`, grouped by channel and status, noting DEMO mode if active."
        )

    @mcp.prompt()
    def marketplace_comparison(start_date: str | None = None, end_date: str | None = None) -> str:
        """Compare sales performance and stock coverage across marketplaces."""
        scope = f"start_date={start_date or 'default'}, end_date={end_date or 'default'}"
        return (
            f"Compare configured marketplaces ({scope}):\n"
            "1. Read `marketplace://channels` and call `list_marketplaces`.\n"
            "2. Call `get_sales_summary` for all channels.\n"
            "3. Call `get_inventory` for stock coverage.\n"
            "Output: side-by-side comparison per channel and currency, without summing different currencies or shared physical stock."
        )

    @mcp.resource("marketplace://channels", mime_type="application/json")
    def channels_resource() -> str:
        """Static, safe overview of supported marketplace channels and active mode."""
        return json.dumps({
            "mode": mode,
            "channels": [{"channel": c, "capabilities": ["orders", "sales_summary", "inventory"]} for c in providers],
            "read_only": True,
        }, indent=2)

    @mcp.resource("marketplace://capabilities", mime_type="application/json")
    def capabilities_resource() -> str:
        """Static summary of MCP tools, pagination limits, prompts, and transports."""
        return json.dumps({
            "tools": ["list_marketplaces", "list_orders", "get_sales_summary", "get_inventory"],
            "pagination": {"min_limit": 1, "max_limit": 100, "default_limit": 20},
            "prompts": [
                "sales_analysis_prompt", "inventory_audit_prompt",
                "daily_sales_report", "inventory_review",
                "pending_orders_review", "marketplace_comparison",
            ],
            "transports": {
                "fastmcp": ["stdio", "streamable-http (/mcp)"],
                "gradio_mcp": ["sse (/gradio_api/mcp/sse)", "schema (/gradio_api/mcp/schema)"],
            },
        }, indent=2)

    @mcp.resource("marketplace://policies", mime_type="application/json")
    def policies_resource() -> str:
        """Security, privacy, and data-interpretation policies for Marketplace Hub MCP."""
        return json.dumps({
            "public_deployment_mode": "DEMO_ONLY",
            "read_only": True,
            "external_side_effects": False,
            "currency_rule": "Never sum amounts across different currencies.",
            "inventory_rule": "Distinguish null (unknown) from 0 (zero); never sum shared physical stock across channels.",
            "sales_rule": "Sum known totals of paid/completed orders only.",
        }, indent=2)

    return mcp
