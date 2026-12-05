"""Minimal smolagents MCP client for Marketplace Hub MCP (Gradio SSE)."""
from __future__ import annotations

import argparse
import os

from smolagents import CodeAgent, InferenceClientModel, ToolCollection

DEFAULT_MCP_URL = "http://127.0.0.1:7860/gradio_api/mcp/sse"


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect smolagents to Marketplace Hub MCP over SSE.")
    parser.add_argument("--url", default=os.getenv("MCP_URL", DEFAULT_MCP_URL), help="Gradio MCP SSE endpoint URL")
    parser.add_argument("--prompt", default="List available marketplaces and summarize January 2026 sales.", help="Agent prompt")
    parser.add_argument("--list-tools", action="store_true", help="Only list discovered MCP tools and exit")
    args = parser.parse_args()

    with ToolCollection.from_mcp({"url": args.url, "transport": "sse"}, trust_remote_code=True) as tool_collection:
        if args.list_tools:
            for tool in tool_collection.tools:
                print(f"- {tool.name}: {tool.description}")
            return

        model = InferenceClientModel(token=os.getenv("HF_TOKEN"))
        agent = CodeAgent(tools=[*tool_collection.tools], model=model)
        result = agent.run(args.prompt)
        print(result)


if __name__ == "__main__":
    main()
