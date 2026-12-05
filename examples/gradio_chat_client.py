"""Independent conversational client using Gradio ChatInterface + smolagents (SSE)."""
from __future__ import annotations

import os

import gradio as gr
from smolagents import CodeAgent, InferenceClientModel, ToolCollection

MCP_URL = os.getenv("MCP_URL", "http://127.0.0.1:7860/gradio_api/mcp/sse")


def chat_fn(message: str, _history: list) -> str:
    """Connect to the MCP server, run one agent turn, and close the MCP session cleanly."""
    token = os.getenv("HF_TOKEN")
    if not token:
        return "Set HF_TOKEN in your environment to run inference with InferenceClientModel."

    with ToolCollection.from_mcp({"url": MCP_URL, "transport": "sse"}, trust_remote_code=True) as tools:
        model = InferenceClientModel(token=token)
        agent = CodeAgent(tools=[*tools.tools], model=model)
        return str(agent.run(message))


demo = gr.ChatInterface(
    fn=chat_fn,
    title="Marketplace Hub MCP — Chat Client",
    description=f"Independent conversational client connected to `{MCP_URL}`.",
)

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7861)
