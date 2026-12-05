---
title: Marketplace Hub MCP
emoji: 📦
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.33.0
app_file: app.py
---

[English](README.md) | [Português (BR)](README.pt-BR.md)

# Marketplace Hub MCP

**Production-derived AI integration for multichannel e-commerce powered by the Model Context Protocol.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-1.12%2B-111827)](https://modelcontextprotocol.io/)
[![FastMCP](https://img.shields.io/badge/FastMCP-stdio%20%7C%20HTTP-0F766E)](https://github.com/modelcontextprotocol/python-sdk)
[![Gradio](https://img.shields.io/badge/Gradio-6.33%20MCP-F97316?logo=gradio&logoColor=white)](https://www.gradio.app/)
[![GitHub Actions](https://github.com/91wallace/marketplace-hub-mcp/actions/workflows/quality.yml/badge.svg)](https://github.com/91wallace/marketplace-hub-mcp/actions/workflows/quality.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-2563EB.svg)](LICENSE)
[![HF MCP Course](https://img.shields.io/badge/Hugging_Face-MCP_Course_Units_1_%26_3-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/learn/mcp-course/unit0/introduction)
[![Origin](https://img.shields.io/badge/Origin-Production_Derived_(Loja3D)-1E293B)](#production-origin--engineering-context)

---

## Project Indicators

| Metric | Value |
| --- | --- |
| Integrated Marketplaces | **2** (`Shopee`, `TikTok Shop`) |
| MCP Tools (Read-Only) | **4** (`list_marketplaces`, `list_orders`, `get_sales_summary`, `get_inventory`) |
| MCP Prompts | **6** (`sales_analysis_prompt`, `inventory_audit_prompt`, `daily_sales_report`, `inventory_review`, `pending_orders_review`, `marketplace_comparison`) |
| MCP Resources | **3** (`marketplace://channels`, `marketplace://capabilities`, `marketplace://policies`) |
| Transports | **3** (`stdio`, `Streamable HTTP /mcp`, `Gradio SSE /gradio_api/mcp/sse`) |
| Automated Tests | **29 passed** (`pytest -q`) |
| License | **Apache 2.0** ([`LICENSE`](LICENSE)) |

---

## Production Origin & Engineering Context

Marketplace Hub MCP is an independent, sanitized, open-source MCP layer extracted from **Loja3D**, a real multichannel e-commerce management system used daily in production.

In daily operations, sellers managing multiple marketplaces face fragmented APIs, inconsistent pagination, distinct request-signing schemes, and the risk of misinterpreting shared physical inventory or multi-currency sales. Loja3D solves this by centralizing official **Shopee** and **TikTok Shop** integrations behind a unified architecture.

### Production System vs. Public MCP Repository

| Aspect | Loja3D (Production System) | Marketplace Hub MCP (Public Repository) |
| --- | --- | --- |
| **Scope** | Full commercial operations (orders, catalog, stock sync, operational workflows) | **Read-only** analytics & auditing (`DEMO` offline fixtures + optional `LIVE` read-only) |
| **Credentials** | Production store tokens & OAuth lifecycle | **Zero credentials** in repo; env-var configuration only; public entrypoints force `DEMO` |
| **Purpose** | Daily multichannel store management | AI-agent integration, engineering portfolio, and MCP architecture demonstration |

---

## Technical Highlights

- **Python & FastMCP:** Typed MCP server exposing Tools, Resources, and Prompts over `stdio` and `Streamable HTTP`.
- **Gradio Native MCP:** `app.py` uses `gradio[mcp]` (`launch(mcp_server=True)`) to expose all 4 tools over `SSE` (`/gradio_api/mcp/sse`) and JSON Schema (`/gradio_api/mcp/schema`).
- **Official REST APIs & Request Signing:** Production-derived Shopee (HMAC-SHA256) and TikTok Shop (signed query parameters) read-only connectors.
- **Modular Provider Registry:** `register_provider()` in [`marketplace_hub_mcp/core.py`](marketplace_hub_mcp/core.py) allows adding new channels (e.g., Mercado Livre, Amazon, Shein) without modifying tool logic.
- **Strict DEMO vs. LIVE Separation:** `create_server(force_demo=True)` guarantees public entrypoints (`app.py`, `space.py`) never touch `LIVE` variables or external APIs.
- **Typed Schemas & Safe Pagination:** Pydantic validation (`Order`, `Inventory`, `Page`), opaque URL-safe cursors, bounded `limit` (`1..100`), and safe exception handling without leaking raw responses.
- **CI/CD & Quality Gates:** GitHub Actions ([`.github/workflows/quality.yml`](.github/workflows/quality.yml)) running `pytest`, `ruff`, `pip-audit`, and `gitleaks`, plus `Dockerfile` packaging.

---

## Architecture

```mermaid
flowchart LR
  Clients["AI Agents & MCP Clients\n(Claude Desktop, Cursor, SmolAgents, HuggingFace.js, Tiny Agents)"]
  Clients -->|stdio or /mcp| FastMCP["FastMCP Server\n(Tools, Resources, Prompts)"]
  Clients -->|"/gradio_api/mcp/sse"| Gradio["Gradio Native MCP\n(app.py / UI + Tools)"]
  FastMCP --> Services["Validated Read-Only Services\n(Pagination, Currency & Stock Rules)"]
  Gradio --> Services
  Services --> Registry["Provider Registry\n(core.py)"]
  Registry --> Demo["DEMO Synthetic Fixtures\n(Offline, Zero Credentials)"]
  Registry --> Live["LIVE Store Connectors\n(Shopee & TikTok Shop)"]
  Registry -.->|Extensible| Future["Future Channels\n(Mercado Livre, Amazon, Shein)"]
```

---

## Natural-Language Use Cases

All public demonstrations run exclusively on **synthetic DEMO data**:

- *"What was my revenue by marketplace?"* -> `list_marketplaces` + `get_sales_summary` (keeps currencies separate)
- *"Which products are out of stock?"* -> `get_inventory` (distinguishes `0` from `null` unknown stock)
- *"Which orders are pending?"* -> `pending_orders_review` prompt + `list_orders`
- *"Compare Shopee sales with TikTok Shop."* -> `marketplace_comparison` prompt + `get_sales_summary` + `get_inventory`
- *"Generate a daily sales report."* -> `daily_sales_report` prompt + `get_sales_summary`
- *"Perform a multichannel inventory audit."* -> `inventory_audit_prompt` + `get_inventory` (never sums shared physical stock)

---

## Quick Start (Zero Credentials, Local)

Run locally in 3 commands—no credentials, database, or paid services required:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

- **Gradio UI & Native MCP:** `http://127.0.0.1:7860/` (SSE: `/gradio_api/mcp/sse`, Schema: `/gradio_api/mcp/schema`)
- **FastMCP Streamable HTTP + Gradio:** `.\.venv\Scripts\python.exe space.py` (UI: `/demo/`, MCP: `/mcp`)
- **FastMCP `stdio`:** `.\.venv\Scripts\python.exe -m marketplace_hub_mcp`

### Client Integrations

- **Claude Desktop / Cursor:** [`examples/claude_desktop.json`](examples/claude_desktop.json), [`examples/cursor.json`](examples/cursor.json)
- **Generic / `mcp-remote` (SSE):** [`examples/mcp.json`](examples/mcp.json), [`examples/config.json`](examples/config.json)
- **SmolAgents (SSE):** [`examples/smolagents_client.py`](examples/smolagents_client.py)
- **Gradio `ChatInterface` + SmolAgents:** [`examples/gradio_chat_client.py`](examples/gradio_chat_client.py)
- **HuggingFace.js (`@huggingface/mcp-client`):** [`examples/huggingface_js_client.mjs`](examples/huggingface_js_client.mjs)
- **Tiny Agents & Local Inference (Optional):** [`examples/tiny_agent/agent.json`](examples/tiny_agent/agent.json) + [`examples/tiny_agent/PROMPT.md`](examples/tiny_agent/PROMPT.md) (configurable `endpointUrl` for local OpenAI-compatible servers such as Lemonade Server; no AMD hardware or local LLM required)
- **Isolated Event Workflow Demo (Unit 3):** [`examples/event_workflow_demo.py`](examples/event_workflow_demo.py)

---

## Security & Operational Boundaries

- **No credentials or real operational data** are stored in this repository; `LIVE` mode is configured strictly via environment variables (see [`.env.example`](.env.example)).
- **Mandatory DEMO mode** on public entrypoints (`app.py` and `space.py` call `create_server(force_demo=True)`).
- **Read-only public tools** with zero external side effects.
- **Automated checks** in CI: `pytest`, `ruff`, `pip-audit`, and `gitleaks` ([`.github/workflows/quality.yml`](.github/workflows/quality.yml)).
- *Scope note:* Automated tests validate the public MCP layer using synthetic fixtures and mocked HTTP responses; they do not replace operational validation of Loja3D's production connectors. No software system offers absolute security guarantees.

---

## Hugging Face MCP Course Certifications & Alignment

Both **Unit 1 (MCP Fundamentals)** and **Unit 3 (Advanced MCP Workflows)** certifications have been **obtained**:

- **Unit 3 Certificate (Commit):** https://huggingface.co/datasets/context-course/certificates/commit/e0048545be2ded928715b9a6e1f788a394c42e85
- *Hosting Note:* Public Hugging Face Spaces hosting for Gradio/Docker SDKs currently returns `402 Payment Required` on free accounts (PRO subscription required). The local Gradio MCP and FastMCP demonstrations remain 100% free and functional.

| Course Topic | Status | Marketplace Hub MCP Evidence |
| --- | --- | --- |
| **Unit 2 — Gradio MCP Server (`gradio[mcp]`, `launch(mcp_server=True)`)** | `VALIDADO` | [`app.py`](app.py) + [`tests/test_gradio_mcp.py`](tests/test_gradio_mcp.py) (`/gradio_api/mcp/sse`, `/gradio_api/mcp/schema`) |
| **Unit 2 — `smolagents`, `HuggingFace.js`, `mcp-remote`, `ChatInterface`** | `IMPLEMENTADO` | [`examples/smolagents_client.py`](examples/smolagents_client.py), [`examples/huggingface_js_client.mjs`](examples/huggingface_js_client.mjs), [`examples/mcp.json`](examples/mcp.json), [`examples/gradio_chat_client.py`](examples/gradio_chat_client.py) |
| **Unit 2 — Local Tiny Agents (Optional)** | `DOCUMENTADO` | [`examples/tiny_agent/agent.json`](examples/tiny_agent/agent.json) + [`examples/tiny_agent/PROMPT.md`](examples/tiny_agent/PROMPT.md) |
| **Unit 3 — Module 1: MCP Tools & Large Pagination** | `VALIDADO` | 4 read-only tools, `limit` 1..100, 250-order pagination test in [`tests/test_unit3_primitives.py`](tests/test_unit3_primitives.py) |
| **Unit 3 — Module 2: MCP Prompts (`@mcp.prompt()`)** | `VALIDADO` | 6 prompts in [`marketplace_hub_mcp/core.py`](marketplace_hub_mcp/core.py), tested via `list_prompts`/`get_prompt` |
| **Unit 3 — MCP Resources (`@mcp.resource()`)** | `VALIDADO` | `marketplace://channels`, `marketplace://capabilities`, `marketplace://policies` |
| **Unit 3 — Modules 2 & 3: Event-Driven Workflow Demo** | `VALIDADO` | Isolated synthetic demo in [`examples/event_workflow_demo.py`](examples/event_workflow_demo.py) |
| **Unit 3 — Claude Code CLI Validation** | `BLOQUEADO` | `claude` CLI not installed locally; 3-primitive workflow validated via official Python MCP `ClientSession` |
| **Unit 3 — Git Analysis / MCP Roots / Webhooks / Slack** | `NÃO APLICÁVEL` | Outside e-commerce read-only scope; zero external side effects |
| **Unit 3 — Official Certification** | `CONCLUÍDO` | Obtained ([certificate commit](https://huggingface.co/datasets/context-course/certificates/commit/e0048545be2ded928715b9a6e1f788a394c42e85)) |
