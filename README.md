---
title: Marketplace Hub MCP
emoji: 📦
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
---

# Marketplace Hub MCP

Read-only FastMCP server for synthetic Shopee and TikTok Shop order and inventory demonstrations. The public Space always uses DEMO fixtures. No credentials, database or network egress is needed for DEMO.

```mermaid
flowchart LR
  Client[MCP client] -->|stdio or /mcp| FastMCP
  Browser[Browser] -->|/demo| Gradio
  FastMCP --> Services[Validated read services]
  Gradio --> Services
  Services --> Registry[Provider registry]
  Registry --> Demo[DEMO synthetic fixtures]
  Registry --> Live[LIVE store APIs]
```

## Install and run

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m marketplace_hub_mcp
```

Windows MCP client configuration (stdio):

```json
{"mcpServers":{"marketplace-hub-mcp":{"command":"C:\\path\\to\\marketplace-hub-mcp\\.venv\\Scripts\\python.exe","args":["-m","marketplace_hub_mcp"],"env":{"DEMO_MODE":"true"}}}}
```

Claude Desktop uses [`examples/claude_desktop.json`](examples/claude_desktop.json) in its configuration file. Cursor uses [`examples/cursor.json`](examples/cursor.json) in `.cursor/mcp.json`. Replace the example path with your local absolute path. Both example files are checked as JSON in the test suite.

For Streamable HTTP run `python space.py` and connect to `http://localhost:7860/mcp`. This entry point forces DEMO even with LIVE variables present.

| Tool | Purpose |
| --- | --- |
| `list_marketplaces` | Channels, capabilities and effective mode |
| `list_orders` | Minimal paged order records |
| `get_sales_summary` | Estimated gross order sales across every page |
| `get_inventory` | SKU and warehouse balances, with unknown stock as null |

| Parameter | Tools | Meaning |
| --- | --- | --- |
| `channel` | orders, summary, inventory | Optional `shopee` or `tiktok_shop`; omit for all configured channels |
| `start_date`, `end_date` | orders, summary | Optional inclusive ISO dates, `YYYY-MM-DD` |
| `cursor` | orders, inventory | Opaque continuation returned by the previous page |
| `limit` | orders, inventory | Page size from 1 to 100 |
| `sku` | inventory | Optional exact SKU filter |

## Reproducible DEMO

```powershell
python -c "from marketplace_hub_mcp.demo import DemoProvider; print(DemoProvider('shopee').orders(None,None,None,2))"
```

Output from the command:

```text
{'items': [{'channel': 'shopee', 'id': 'demo-s-1', 'status': 'paid', 'date': '2026-01-02', 'currency': 'BRL', 'amount': '40.00'}, {'channel': 'shopee', 'id': 'demo-s-2', 'status': 'cancelled', 'date': '2026-01-03', 'currency': 'BRL', 'amount': '20.00'}], 'next_cursor': '2'}
```

## LIVE configuration

Copy `.env.example` values into process environment or a local `.env`. Set `DEMO_MODE=false`, `LIVE_CHANNEL=shopee`, `tiktok_shop`, or `shopee,tiktok_shop`, and every variable for each enabled channel. Each channel represents one configured store. Tokens must belong to a store authorized by the operator. The server does not initiate OAuth or refresh tokens; renew them outside the server. Incomplete configuration reports missing variable names. No demo records are returned on LIVE errors.

Estimated sales sum order totals for paid or completed orders. Cancelled, refunded and unpaid orders are excluded. Partial refunds are not deducted because settlement data is unavailable; results are not accounting revenue. Unknown status is excluded. Currency groups remain separate. Inventory from multiple channels can represent shared physical stock and must not be added together.

LIVE has not been homologated against a test store. Shopee inventory retrieves model stock for listed products; records without remote stock remain unknown. TikTok inventory reads product search snapshots. Inventory scans are bounded to 1,000 product pages per request. Shopee order searches are split into 15-day windows. TikTok order searches use the requested period and API page tokens. With no dates, LIVE queries the latest 14 days. Order totals, refunds, currency and warehouse fields depend on marketplace response fields and scopes. HTTP transport, signatures, redirects, API failures, and model mapping have been checked with synthetic responses only; store-level homologation is still required before operational use.

## Hugging Face Spaces

Create a Docker Space and upload this project after review. Its README metadata selects Docker and port 7860. The landing page is `/`, the Gradio demo is `/demo/`, and the remote MCP URL is `https://<owner>-<space>.hf.space/mcp`. Set `SPACE_HOST` to the exact public hostname if the platform hostname differs from the derived Space ID. Host and browser Origin are allowlisted by the installed MCP SDK. The entry point forces DEMO even if LIVE environment variables are present. The Space is not deployed by this repository.

## MCP Course mapping

The [official course introduction](https://huggingface.co/learn/mcp-course/unit0/introduction) says the fundamentals certificate requires Unit 1, while the completion certificate requires the use case units 2 and 3. This repository demonstrates tools and transports from Unit 1 and supplies a Gradio interface, client checks and Docker Space packaging aligned with the [Unit 2 application exercise](https://huggingface.co/learn/mcp-course/unit2/introduction). Deployment, Unit 3 work and course submission remain separate actions.

## Local quality checks

```powershell
py -m pip install -r requirements-dev.txt
py -m pytest -q
py -m ruff check .
py -m pip_audit -r requirements.txt
```

Run checks with `python -m pytest -q`.
