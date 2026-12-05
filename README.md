---
title: Marketplace Hub MCP
emoji: 📦
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.33.0
app_file: app.py
---

# Marketplace Hub MCP

Open-source, read-only **FastMCP** server for **Shopee** and **TikTok Shop** e-commerce integrations, supporting **DEMO** (offline synthetic fixtures) and **LIVE** modes, **stdio** and **Streamable HTTP** transports, and an interactive **Gradio** interface.

Derived from the production marketplace connectors of **Loja3D**, a real multi-channel e-commerce management application. The Shopee and TikTok Shop integrations are operationally validated in daily production use; this repository packages a clean, read-only, security-audited MCP layer on top of that architecture for AI agents, portfolio demonstration, and the [Hugging Face MCP Course](https://huggingface.co/learn/mcp-course/unit0/introduction).

- **GitHub Repository:** https://github.com/91wallace/marketplace-hub-mcp
- **License:** Apache 2.0 ([`LICENSE`](LICENSE))
- **Security Policy:** [`SECURITY.md`](SECURITY.md)

```mermaid
flowchart LR
  Client[MCP Client / AI Agent] -->|stdio or /mcp| FastMCP
  Browser[Browser] -->|/demo| Gradio
  FastMCP --> Services[Validated Read-Only Services]
  Gradio --> Services
  Services --> Registry[Provider Registry]
  Registry --> Demo[DEMO Synthetic Fixtures]
  Registry --> Live[LIVE Store APIs]
```

## Capabilities

### MCP Tools (Read-Only)

| Tool | Purpose |
| --- | --- |
| `list_marketplaces` | Channels, capabilities, and effective mode (`demo` or `live`) |
| `list_orders` | Minimal paged order records |
| `get_sales_summary` | Estimated gross paid/completed order sales across every page |
| `get_inventory` | SKU and warehouse balances, with unknown stock as `null` |

### MCP Prompts

| Prompt | Purpose |
| --- | --- |
| `sales_analysis_prompt` | Guides AI assistants through currency-safe sales analysis using `list_marketplaces`, `get_sales_summary`, and `list_orders` |
| `inventory_audit_prompt` | Guides AI assistants through stock auditing using `list_marketplaces` and `get_inventory` without summing shared physical stock |
| `daily_sales_report` | Structured daily sales report with mode verification and data-limitation notes |
| `inventory_review` | Stock balance review highlighting `0` (out of stock) vs `null` (unknown) |
| `pending_orders_review` | Non-completed/pending orders review within a date window |
| `marketplace_comparison` | Side-by-side comparison of sales and inventory across channels |

### MCP Resources (Static & Safe)

| Resource URI | Purpose |
| --- | --- |
| `marketplace://channels` | Supported channels (`shopee`, `tiktok_shop`), active mode, and read-only scope |
| `marketplace://capabilities` | Read-only tools, pagination limits (`1..100`), prompts, and transport support |
| `marketplace://policies` | DEMO-only public policy, currency separation, and shared-stock rules |

### Transport & Primitive Support

| Server / Transport | Tools | Resources | Prompts |
| --- | --- | --- | --- |
| FastMCP (`stdio`, `Streamable HTTP /mcp`) | Yes | Yes | Yes |
| Gradio Native MCP (`SSE /gradio_api/mcp/sse`, `/gradio_api/mcp/schema`) | Yes | — | — |

### Tool Parameters

| Parameter | Tools | Meaning |
| --- | --- | --- |
| `channel` | orders, summary, inventory | Optional `shopee` or `tiktok_shop`; omit for all configured channels |
| `start_date`, `end_date` | orders, summary | Optional inclusive ISO dates, `YYYY-MM-DD` |
| `cursor` | orders, inventory | Opaque continuation returned by the previous page |
| `limit` | orders, inventory | Page size from 1 to 100 |
| `sku` | inventory | Optional exact SKU filter |

## Install and Run (Local)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m marketplace_hub_mcp
```

### MCP Client Configuration (stdio)

- **Claude Desktop:** [`examples/claude_desktop.json`](examples/claude_desktop.json)
- **Cursor:** [`examples/cursor.json`](examples/cursor.json) (`.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "marketplace-hub-mcp": {
      "command": "C:\\path\\to\\marketplace-hub-mcp\\.venv\\Scripts\\python.exe",
      "args": ["-m", "marketplace_hub_mcp"],
      "env": { "DEMO_MODE": "true" }
    }
  }
}
```

### Gradio Native MCP Server (`app.py`, Hugging Face Spaces SDK)

Run `python app.py` and open `http://localhost:7860/`. `app.py` launches Gradio with `mcp_server=True` and strictly enforces DEMO mode (`create_server(force_demo=True)`):

- **Gradio MCP SSE endpoint:** `http://localhost:7860/gradio_api/mcp/sse`
- **Gradio MCP Schema endpoint:** `http://localhost:7860/gradio_api/mcp/schema`

Minimal client examples:
- **smolagents:** [`examples/smolagents_client.py`](examples/smolagents_client.py)
- **Gradio ChatInterface + smolagents:** [`examples/gradio_chat_client.py`](examples/gradio_chat_client.py)
- **HuggingFace.js (`@huggingface/mcp-client`):** [`examples/huggingface_js_client.mjs`](examples/huggingface_js_client.mjs)
- **Generic / Claude Code / `mcp-remote`:** [`examples/mcp.json`](examples/mcp.json), [`examples/config.json`](examples/config.json)
- **Isolated Event Workflow Demo (Unit 3):** [`examples/event_workflow_demo.py`](examples/event_workflow_demo.py)

### Streamable HTTP + Gradio (`space.py`, FastMCP)

Run `python space.py` and open `http://localhost:7860/` (redirects to `/demo/`). Connect MCP clients to `http://localhost:7860/mcp`. `space.py` calls `create_server(force_demo=True)`, so it strictly enforces DEMO mode even if LIVE environment variables are present.

### Tiny Agents & Local Inference (Optional)

Following the Hugging Face MCP Course (*Local Tiny Agents with AMD NPU and iGPU Acceleration*), you can optionally run **Tiny Agents** against a local OpenAI-compatible inference server (such as **Lemonade Server** on AMD NPU/iGPU/CPU, or any other local OpenAI-compatible runner) so commercial data stays local without being sent to external inference providers:

- **Agent config:** [`examples/tiny_agent/agent.json`](examples/tiny_agent/agent.json) (configurable `endpointUrl`, default `http://localhost:8000/api/v1`, connected to `/gradio_api/mcp/sse`).
- **System prompt:** [`examples/tiny_agent/PROMPT.md`](examples/tiny_agent/PROMPT.md) (specialized in read-only marketplace, order, sales, and inventory queries).
- **Optional & hardware-agnostic:** No AMD hardware, Lemonade Server, heavy models, Desktop Commander, or filesystem access are required or installed by this repository.
- **Transports:** `SSE` (`/gradio_api/mcp/sse` via `app.py`), `stdio` (`python -m marketplace_hub_mcp`), and `Streamable HTTP` (`/mcp` via `space.py`) are preserved according to each client's support.
- **Tested vs. Documented:** Automated `pytest` checks verify core logic, `stdio`, `Streamable HTTP`, Gradio `SSE` + `/schema`, and the structural validity of `examples/tiny_agent/agent.json`. Running Tiny Agents against an external local LLM runtime (e.g., Lemonade Server) is a **documented configuration** and is not executed in CI.

## DEMO vs. LIVE Modes

- **DEMO mode (`DEMO_MODE=true`, default):** Uses exclusively synthetic offline fixtures. Zero credentials, database, or network egress required. Public deployments (`space.py`) always force DEMO mode.
- **LIVE mode (`DEMO_MODE=false`):** Connects to official Shopee and TikTok Shop APIs using store credentials supplied via environment variables or a local `.env` (see [`.env.example`](.env.example)). Set `LIVE_CHANNEL=shopee`, `tiktok_shop`, or `shopee,tiktok_shop`. OAuth/token renewal is handled externally. No demo records are returned on LIVE errors.

## Hugging Face Spaces & MCP Course Alignment

This project is configured with `sdk: gradio` (`app.py`) for Hugging Face Spaces, while preserving `space.py` and `Dockerfile` (`python:3.12-slim`, port `7860`, `DEMO_MODE=true`) for FastMCP Streamable HTTP deployments.

### Units 2 & 3 Correspondence Matrix

| Course Topic | Status | Marketplace Hub MCP Evidence |
| --- | --- | --- |
| **Unit 2 — Gradio MCP Server (`gradio[mcp]`, `launch(mcp_server=True)`)** | `VALIDADO` | [`app.py`](app.py) + [`tests/test_gradio_mcp.py`](tests/test_gradio_mcp.py) (`/gradio_api/mcp/sse`, `/gradio_api/mcp/schema`) |
| **Unit 2 — `smolagents`, `HuggingFace.js`, `mcp-remote`, `ChatInterface`** | `IMPLEMENTADO` | [`examples/smolagents_client.py`](examples/smolagents_client.py), [`examples/huggingface_js_client.mjs`](examples/huggingface_js_client.mjs), [`examples/mcp.json`](examples/mcp.json), [`examples/gradio_chat_client.py`](examples/gradio_chat_client.py) |
| **Unit 2 — Local Tiny Agents (Optional)** | `DOCUMENTADO` | [`examples/tiny_agent/agent.json`](examples/tiny_agent/agent.json) + [`examples/tiny_agent/PROMPT.md`](examples/tiny_agent/PROMPT.md) (structural JSON validated in `tests/test_examples.py`) |
| **Unit 3 — Module 1: MCP Tools & Large Pagination** | `VALIDADO` | 4 read-only tools, `limit` 1..100, cursor pagination, 250-order pagination test in [`tests/test_unit3_primitives.py`](tests/test_unit3_primitives.py) |
| **Unit 3 — Module 2: MCP Prompts (`@mcp.prompt()`)** | `VALIDADO` | 6 prompts in [`marketplace_hub_mcp/core.py`](marketplace_hub_mcp/core.py), tested via `list_prompts`/`get_prompt` |
| **Unit 3 — MCP Resources (`@mcp.resource()`)** | `VALIDADO` | `marketplace://channels`, `marketplace://capabilities`, `marketplace://policies`, tested via `list_resources`/`read_resource` |
| **Unit 3 — Modules 2 & 3: Event-Driven Workflow Demo** | `VALIDADO` | Isolated synthetic demo in [`examples/event_workflow_demo.py`](examples/event_workflow_demo.py), tested in `tests/test_unit3_primitives.py` |
| **Unit 3 — Claude Code CLI Validation** | `BLOQUEADO` | `claude` CLI is not installed in this local environment; 3-primitive workflow validated via official Python MCP `ClientSession` |
| **Unit 3 — Git Analysis / MCP Roots / Real Webhooks / Slack** | `NÃO APLICÁVEL` | Outside e-commerce read-only scope; zero external side effects |
| **Unit 3 — Official Certification Quiz** | `PENDENTE` | Requires manual completion by the user at https://huggingface.co/learn/mcp-course/unit3/certificate and https://huggingface.co/spaces/mcp-course/unit_3_quiz |

> **Certification Note:** Educational content and this portfolio project demonstrate the course concepts, but **do not** automatically grant certification. You must complete the official quiz at https://huggingface.co/spaces/mcp-course/unit_3_quiz while logged into Hugging Face.

## Quality & Security Checks

Verified locally and in GitHub Actions (`.github/workflows/quality.yml`):

- `python -m pytest -q` — 20 automated tests passing (unit, regression, and stdio/HTTP transport tests with synthetic HTTP responses)
- `ruff check .` — 0 lint errors
- `pip-audit -r requirements.txt` — 0 known vulnerabilities
- `gitleaks` — 0 secrets/leaks detected

## Future Extensibility

The modular provider registry in [`marketplace_hub_mcp/core.py`](marketplace_hub_mcp/core.py) is designed to support additional marketplaces (such as Mercado Livre, Amazon, and Shein) without changing the MCP tool surface.
