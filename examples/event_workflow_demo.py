"""Isolated synthetic event-driven workflow demo (Unit 3 Modules 2 & 3).

Demonstrates:
1. Ingestion and validation of a synthetic commercial event.
2. Bounded in-memory storage.
3. Querying events via a demonstrative MCP tool.
4. Formatting an alert using an MCP prompt.
5. Simulated notification delivery (in-memory only, zero external side effects).
"""
from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass

from mcp.server.fastmcp import FastMCP


@dataclass(frozen=True)
class SyntheticEvent:
    event_id: str
    event_type: str
    channel: str
    summary: str
    severity: str = "info"


class EventStore:
    """Bounded in-memory store for synthetic e-commerce events."""

    def __init__(self, max_events: int = 50) -> None:
        self._events: deque[SyntheticEvent] = deque(maxlen=max_events)
        self.delivered_alerts: list[dict[str, str]] = []

    def ingest(self, event: SyntheticEvent) -> SyntheticEvent:
        if not event.event_id or not event.event_type or event.channel not in ("shopee", "tiktok_shop"):
            raise ValueError("Invalid synthetic event")
        self._events.append(event)
        return event

    def recent(self, limit: int = 10) -> list[dict[str, str]]:
        items = list(self._events)[-max(1, min(limit, 50)):]
        return [asdict(item) for item in items]

    def dispatch_simulated_alert(self, title: str, body: str) -> dict[str, str]:
        alert = {"channel": "simulated-log", "title": title, "body": body, "status": "delivered"}
        self.delivered_alerts.append(alert)
        return alert


def create_event_demo_server(store: EventStore) -> FastMCP:
    """Create an isolated FastMCP server for the synthetic event workflow demo."""
    mcp = FastMCP("marketplace-event-demo")

    @mcp.tool()
    def list_recent_events(limit: int = 10) -> dict:
        """List recent synthetic commercial events from the bounded store."""
        return {"mode": "demo", "events": store.recent(limit=limit)}

    @mcp.prompt()
    def event_alert_prompt(event_type: str = "inventory.low_stock") -> str:
        """Guide an assistant to inspect synthetic events and draft an operational alert."""
        return (
            f"Inspect recent `{event_type}` events using `list_recent_events` "
            "and produce a concise operational alert with channel, affected SKU/order, and recommended check."
        )

    return mcp
