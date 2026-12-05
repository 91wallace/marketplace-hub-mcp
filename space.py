"""Public DEMO-only Gradio home and FastMCP Streamable HTTP endpoint."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
os.environ["HF_HUB_OFFLINE"] = "1"

import gradio as gr
import uvicorn
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from mcp.server.transport_security import TransportSecuritySettings
from starlette.routing import Route

from marketplace_hub_mcp.core import create_server

# The force_demo path never reads LIVE variables or creates LIVE providers.
mcp = create_server(force_demo=True)
tools = {name: tool.fn for name, tool in mcp._tool_manager._tools.items()}

space_id = os.getenv("SPACE_ID") or os.getenv("HF_SPACE_ID")
space_host = os.getenv("SPACE_HOST") or (space_id.lower().replace("/", "-") + ".hf.space" if space_id else None)
allowed_hosts = ["127.0.0.1:7860", "localhost:7860"] + ([space_host] if space_host else [])
allowed_origins = ["http://127.0.0.1:7860", "http://localhost:7860"] + (["https://" + space_host] if space_host else [])
mcp.settings.transport_security = TransportSecuritySettings(
    enable_dns_rebinding_protection=True, allowed_hosts=allowed_hosts, allowed_origins=allowed_origins)
mcp.settings.streamable_http_path = "/"

with gr.Blocks(title="Marketplace Hub MCP") as demo:
    gr.Markdown("# Marketplace Hub MCP\n[MODO DEMO] Synthetic, read-only data. The MCP endpoint is `/mcp`.")
    with gr.Row():
        action = gr.Dropdown(["Sales summary", "Orders", "Inventory"], value="Sales summary", label="Query")
        channel = gr.Dropdown(["All", "shopee", "tiktok_shop"], value="All", label="Marketplace")
    with gr.Row():
        start = gr.Textbox(label="Start date YYYY-MM-DD", value="2026-01-01")
        end = gr.Textbox(label="End date YYYY-MM-DD", value="2026-01-31")
        sku = gr.Textbox(label="SKU filter (inventory)")
    output = gr.JSON(label="Structured tool result")

    def query(action_name: str, selected: str, start_date: str, end_date: str, sku_filter: str) -> dict:
        """Invoke the same service methods used by MCP tools."""
        name = None if selected == "All" else selected
        if action_name == "Sales summary": return tools["get_sales_summary"](name, start_date or None, end_date or None)
        if action_name == "Orders": return tools["list_orders"](name, start_date or None, end_date or None)
        return tools["get_inventory"](name, sku_filter or None)

    gr.Button("Run query").click(query, [action, channel, start, end, sku], output)

mcp_app = mcp.streamable_http_app()

@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with mcp.session_manager.run():
        yield

app = FastAPI(lifespan=lifespan)
app.router.routes.insert(0, Route("/mcp", endpoint=mcp_app.routes[0].endpoint))

@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/demo/")

app = gr.mount_gradio_app(app, demo, path="/demo")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
