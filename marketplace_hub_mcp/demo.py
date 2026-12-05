"""Deterministic synthetic offline providers."""
from __future__ import annotations

from .core import ProviderError

ORDERS = {
 "shopee": [
  {"id":"demo-s-1","status":"paid","date":"2026-01-02","currency":"BRL","amount":"40.00"},
  {"id":"demo-s-2","status":"cancelled","date":"2026-01-03","currency":"BRL","amount":"20.00"},
  {"id":"demo-s-3","status":"completed","date":"2026-01-04","currency":"BRL","amount":"60.00"}],
 "tiktok_shop": [
  {"id":"demo-t-1","status":"paid","date":"2026-01-02","currency":"BRL","amount":"30.00"},
  {"id":"demo-t-2","status":"refunded","date":"2026-01-05","currency":"BRL","amount":"10.00"},
  {"id":"demo-t-3","status":"unpaid","date":"2026-01-06","currency":"BRL","amount":"15.00"}]}
INVENTORY = {
 "shopee": [{"sku":"DEMO-RED","warehouse":"demo-warehouse","quantity":0},{"sku":"DEMO-BLUE","warehouse":None,"quantity":None}],
 "tiktok_shop": [{"sku":"DEMO-RED","warehouse":"demo-warehouse","quantity":4},{"sku":"DEMO-GREEN","warehouse":"demo-warehouse","quantity":7}]}

def page(items: list[dict], cursor: str | None, limit: int) -> dict:
    try: offset = int(cursor or "0")
    except ValueError as exc: raise ProviderError("invalid cursor") from exc
    if offset < 0 or offset > len(items): raise ProviderError("invalid cursor")
    end = offset + limit
    return {"items": items[offset:end], "next_cursor": str(end) if end < len(items) else None}

class DemoProvider:
    def __init__(self, channel: str): self.channel = channel
    def orders(self, start: str | None, end: str | None, cursor: str | None, limit: int) -> dict:
        items = [{"channel": self.channel, **o} for o in ORDERS[self.channel] if (not start or o["date"] >= start) and (not end or o["date"] <= end)]
        return page(items, cursor, limit)
    def inventory(self, sku: str | None, cursor: str | None, limit: int) -> dict:
        return page([{"channel": self.channel, **i} for i in INVENTORY[self.channel] if not sku or i["sku"] == sku], cursor, limit)
