"""Public DEMO-only Gradio SDK entrypoint with native Gradio MCP server."""
from __future__ import annotations

import os

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import gradio as gr

from marketplace_hub_mcp.core import create_server

# The force_demo path never reads LIVE variables or creates LIVE providers.
_mcp = create_server(force_demo=True)
_tools = {name: tool.fn for name, tool in _mcp._tool_manager._tools.items()}


def list_marketplaces() -> dict:
    """List available marketplace channels, capabilities, and effective mode.

    Returns:
        dict: Structured response with active DEMO mode, banner, and channel capabilities.
    """
    return _tools["list_marketplaces"]()


def list_orders(
    channel: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> dict:
    """List minimal paged orders from configured marketplace channels.

    Args:
        channel: Optional marketplace channel ('shopee' or 'tiktok_shop').
        start_date: Optional inclusive start date in YYYY-MM-DD format.
        end_date: Optional inclusive end date in YYYY-MM-DD format.
        cursor: Optional opaque pagination cursor from a previous response.
        limit: Page size from 1 to 100 (default 20).

    Returns:
        dict: Structured response with orders list, next_cursor, and DEMO mode metadata.
    """
    return _tools["list_orders"](
        channel or None,
        start_date or None,
        end_date or None,
        cursor or None,
        int(limit),
    )


def get_sales_summary(
    channel: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict:
    """Estimate gross paid/completed order sales by channel and currency across all pages.

    Args:
        channel: Optional marketplace channel ('shopee' or 'tiktok_shop').
        start_date: Optional inclusive start date in YYYY-MM-DD format.
        end_date: Optional inclusive end date in YYYY-MM-DD format.

    Returns:
        dict: Structured sales summary per channel/currency and consolidated totals.
    """
    return _tools["get_sales_summary"](
        channel or None,
        start_date or None,
        end_date or None,
    )


def get_inventory(
    channel: str | None = None,
    sku: str | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> dict:
    """List stock balances by channel, SKU, and warehouse.

    Args:
        channel: Optional marketplace channel ('shopee' or 'tiktok_shop').
        sku: Optional exact SKU filter.
        cursor: Optional opaque pagination cursor from a previous response.
        limit: Page size from 1 to 100 (default 20).

    Returns:
        dict: Structured inventory list, next_cursor, and shared-stock note.
    """
    return _tools["get_inventory"](
        channel or None,
        sku or None,
        cursor or None,
        int(limit),
    )


with gr.Blocks(title="Marketplace Hub MCP") as demo:
    gr.Markdown(
        "# Marketplace Hub MCP\n"
        "**[MODO DEMO]** Synthetic, read-only e-commerce data for Shopee and TikTok Shop.\n\n"
        "- **Gradio MCP SSE endpoint:** `/gradio_api/mcp/sse`\n"
        "- **Gradio MCP Schema endpoint:** `/gradio_api/mcp/schema`"
    )

    with gr.Tab("Marketplaces"):
        marketplaces_out = gr.JSON(label="Marketplaces")
        gr.Button("List marketplaces").click(
            list_marketplaces,
            inputs=[],
            outputs=marketplaces_out,
            api_name="list_marketplaces",
        )

    with gr.Tab("Orders"):
        with gr.Row():
            orders_channel = gr.Dropdown(["", "shopee", "tiktok_shop"], value="", label="Channel (empty = all)")
            orders_start = gr.Textbox(label="Start date (YYYY-MM-DD)", value="2026-01-01")
            orders_end = gr.Textbox(label="End date (YYYY-MM-DD)", value="2026-01-31")
            orders_cursor = gr.Textbox(label="Cursor (optional)", value="")
            orders_limit = gr.Slider(minimum=1, maximum=100, step=1, value=20, label="Limit")
        orders_out = gr.JSON(label="Orders")
        gr.Button("List orders").click(
            list_orders,
            inputs=[orders_channel, orders_start, orders_end, orders_cursor, orders_limit],
            outputs=orders_out,
            api_name="list_orders",
        )

    with gr.Tab("Sales Summary"):
        with gr.Row():
            sales_channel = gr.Dropdown(["", "shopee", "tiktok_shop"], value="", label="Channel (empty = all)")
            sales_start = gr.Textbox(label="Start date (YYYY-MM-DD)", value="2026-01-01")
            sales_end = gr.Textbox(label="End date (YYYY-MM-DD)", value="2026-01-31")
        sales_out = gr.JSON(label="Sales summary")
        gr.Button("Get sales summary").click(
            get_sales_summary,
            inputs=[sales_channel, sales_start, sales_end],
            outputs=sales_out,
            api_name="get_sales_summary",
        )

    with gr.Tab("Inventory"):
        with gr.Row():
            inv_channel = gr.Dropdown(["", "shopee", "tiktok_shop"], value="", label="Channel (empty = all)")
            inv_sku = gr.Textbox(label="SKU filter (optional)", value="")
            inv_cursor = gr.Textbox(label="Cursor (optional)", value="")
            inv_limit = gr.Slider(minimum=1, maximum=100, step=1, value=20, label="Limit")
        inv_out = gr.JSON(label="Inventory")
        gr.Button("Get inventory").click(
            get_inventory,
            inputs=[inv_channel, inv_sku, inv_cursor, inv_limit],
            outputs=inv_out,
            api_name="get_inventory",
        )


if __name__ == "__main__":
    demo.launch(
        mcp_server=True,
        server_name=os.getenv("HOST", "0.0.0.0"),
        server_port=int(os.getenv("PORT", "7860")),
    )
