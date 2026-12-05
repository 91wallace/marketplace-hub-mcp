[English](README.md) | [Português (BR)](README.pt-BR.md)

# Marketplace Hub MCP

**Integração de IA derivada de produção para e-commerce multicanal com Model Context Protocol.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-1.12%2B-111827)](https://modelcontextprotocol.io/)
[![FastMCP](https://img.shields.io/badge/FastMCP-stdio%20%7C%20HTTP-0F766E)](https://github.com/modelcontextprotocol/python-sdk)
[![Gradio](https://img.shields.io/badge/Gradio-6.33%20MCP-F97316?logo=gradio&logoColor=white)](https://www.gradio.app/)
[![GitHub Actions](https://github.com/91wallace/marketplace-hub-mcp/actions/workflows/quality.yml/badge.svg)](https://github.com/91wallace/marketplace-hub-mcp/actions/workflows/quality.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-2563EB.svg)](LICENSE)
[![HF MCP Course](https://img.shields.io/badge/Hugging_Face-MCP_Course_Units_1_%26_3-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/learn/mcp-course/unit0/introduction)
[![Origem](https://img.shields.io/badge/Origem-Produ%C3%A7%C3%A3o_(Loja3D)-1E293B)](#origem-e-experiência-em-produção)

---

## Indicadores do Projeto

| Métrica | Valor |
| --- | --- |
| Marketplaces integrados | **2** (`Shopee`, `TikTok Shop`) |
| MCP Tools (somente leitura) | **4** (`list_marketplaces`, `list_orders`, `get_sales_summary`, `get_inventory`) |
| MCP Prompts | **6** (`sales_analysis_prompt`, `inventory_audit_prompt`, `daily_sales_report`, `inventory_review`, `pending_orders_review`, `marketplace_comparison`) |
| MCP Resources | **3** (`marketplace://channels`, `marketplace://capabilities`, `marketplace://policies`) |
| Opções de transporte | **3** (`stdio`, `Streamable HTTP /mcp`, `Gradio SSE /gradio_api/mcp/sse`) |
| Testes automatizados | **29 aprovados** (`pytest -q`) |
| Licença | **Apache 2.0** ([`LICENSE`](LICENSE)) |

---

## Origem e Experiência em Produção

O **Marketplace Hub MCP** é uma camada MCP independente, sanitizada e open source extraída do **Loja3D**, um sistema real de gerenciamento de e-commerce multicanal utilizado diariamente em produção.

Na operação diária, vendedores multicanal lidam com APIs fragmentadas, paginação inconsistente, assinaturas criptográficas distintas e o risco de interpretar incorretamente estoques físicos compartilhados ou vendas em moedas diferentes. O Loja3D resolve esse problema centralizando as integrações oficiais da **Shopee** e do **TikTok Shop** em uma arquitetura unificada.

### Sistema em Produção vs. Repositório Público

| Aspecto | Loja3D (Sistema em Produção) | Marketplace Hub MCP (Repositório Público) |
| --- | --- | --- |
| **Escopo** | Operação comercial completa (pedidos, catálogo, sincronização de estoque, fluxos operacionais) | Consultas e auditoria **somente leitura** (fixtures `DEMO` offline + `LIVE` opcional somente leitura) |
| **Credenciais** | Tokens de lojas em produção e ciclo OAuth | **Zero credenciais** no repositório; configuração por variáveis de ambiente; pontos públicos forçam `DEMO` |
| **Finalidade** | Gestão diária de lojas multicanal | Integração com agentes de IA, portfólio de engenharia e demonstração da arquitetura MCP |

---

## Destaques Técnicos

- **Python e FastMCP:** servidor MCP tipado expondo Tools, Resources e Prompts via `stdio` e `Streamable HTTP`.
- **Gradio MCP Nativo:** [`app.py`](app.py) utiliza `gradio[mcp]` (`launch(mcp_server=True)`) expondo as 4 ferramentas via `SSE` (`/gradio_api/mcp/sse`) e JSON Schema (`/gradio_api/mcp/schema`).
- **APIs REST Oficiais e Assinatura de Requisições:** conectores somente leitura derivados de produção para Shopee (HMAC-SHA256) e TikTok Shop (parâmetros assinados).
- **Registro Modular de Providers:** `register_provider()` em [`marketplace_hub_mcp/core.py`](marketplace_hub_mcp/core.py) permite adicionar novos marketplaces (como Mercado Livre, Amazon e Shein) sem alterar a lógica das ferramentas.
- **Separação Estrita DEMO vs. LIVE:** `create_server(force_demo=True)` garante que implantações públicas (`app.py`, `space.py`) nunca acessem variáveis `LIVE` ou APIs externas.
- **Schemas Tipados e Paginação Segura:** validação com Pydantic (`Order`, `Inventory`, `Page`), cursores opacos, `limit` limitado (`1..100`) e tratamento seguro de exceções.
- **CI/CD e Qualidade:** GitHub Actions ([`.github/workflows/quality.yml`](.github/workflows/quality.yml)) com `pytest`, `ruff`, `pip-audit` e `gitleaks`, além de empacotamento `Dockerfile`.

---

## Arquitetura

```mermaid
flowchart LR
  Clients["Agentes de IA e Clientes MCP\n(Claude Desktop, Cursor, SmolAgents, HuggingFace.js, Tiny Agents)"]
  Clients -->|stdio ou /mcp| FastMCP["Servidor FastMCP\n(Tools, Resources, Prompts)"]
  Clients -->|"/gradio_api/mcp/sse"| Gradio["Gradio MCP Nativo\n(app.py / UI + Tools)"]
  FastMCP --> Services["Serviços Somente Leitura Validados\n(Paginação, Moedas e Regras de Estoque)"]
  Gradio --> Services
  Services --> Registry["Registro de Providers\n(core.py)"]
  Registry --> Demo["Dados Sintéticos DEMO\n(Offline, Zero Credenciais)"]
  Registry --> Live["Conectores LIVE\n(Shopee e TikTok Shop)"]
  Registry -.->|Extensível| Future["Novos Marketplaces\n(Mercado Livre, Amazon, Shein)"]
```

---

## Casos de Uso

Todas as demonstrações públicas utilizam exclusivamente **dados sintéticos DEMO**:

- *"Qual foi meu faturamento por marketplace?"* -> `list_marketplaces` + `get_sales_summary` (mantém moedas separadas)
- *"Quais produtos estão sem estoque?"* -> `get_inventory` (diferencia `0` de `null` desconhecido)
- *"Quais pedidos estão pendentes?"* -> prompt `pending_orders_review` + `list_orders`
- *"Compare as vendas da Shopee com as do TikTok Shop."* -> prompt `marketplace_comparison` + `get_sales_summary` + `get_inventory`
- *"Gere um relatório diário de vendas."* -> prompt `daily_sales_report` + `get_sales_summary`
- *"Realize uma auditoria de estoque multicanal."* -> prompt `inventory_audit_prompt` + `get_inventory` (sem somar estoques físicos compartilhados)

---

## Demonstração Rápida (Quick Start)

Execute localmente em 3 comandos, sem credenciais, banco de dados ou serviços pagos:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

- **Gradio UI e MCP Nativo:** `http://127.0.0.1:7860/` (SSE: `/gradio_api/mcp/sse`, Schema: `/gradio_api/mcp/schema`)
- **FastMCP Streamable HTTP + Gradio:** `.\.venv\Scripts\python.exe space.py` (UI: `/demo/`, MCP: `/mcp`)
- **FastMCP `stdio`:** `.\.venv\Scripts\python.exe -m marketplace_hub_mcp`

### Integrações com Clientes

- **Claude Desktop / Cursor:** [`examples/claude_desktop.json`](examples/claude_desktop.json), [`examples/cursor.json`](examples/cursor.json)
- **Genérico / `mcp-remote` (SSE):** [`examples/mcp.json`](examples/mcp.json), [`examples/config.json`](examples/config.json)
- **SmolAgents (SSE):** [`examples/smolagents_client.py`](examples/smolagents_client.py)
- **Gradio `ChatInterface` + SmolAgents:** [`examples/gradio_chat_client.py`](examples/gradio_chat_client.py)
- **HuggingFace.js (`@huggingface/mcp-client`):** [`examples/huggingface_js_client.mjs`](examples/huggingface_js_client.mjs)
- **Tiny Agents e Inferência Local (Opcional):** [`examples/tiny_agent/agent.json`](examples/tiny_agent/agent.json) + [`examples/tiny_agent/PROMPT.md`](examples/tiny_agent/PROMPT.md) (endpoint configurável para servidores locais compatíveis com OpenAI, como Lemonade Server; sem dependência de hardware AMD)
- **Demo Isolada de Eventos (Unidade 3):** [`examples/event_workflow_demo.py`](examples/event_workflow_demo.py)

---

## Segurança e Limites Operacionais

- **Ausência de credenciais e dados operacionais reais** no repositório; o modo `LIVE` é configurado apenas via variáveis de ambiente ([`.env.example`](.env.example)).
- **Modo DEMO obrigatório** nos pontos de entrada públicos (`app.py` e `space.py` chamam `create_server(force_demo=True)`).
- **Ferramentas públicas somente leitura**, sem efeitos colaterais externos.
- **Verificações automatizadas** no CI: `pytest`, `ruff`, `pip-audit` e `gitleaks` ([`.github/workflows/quality.yml`](.github/workflows/quality.yml)).
- *Nota de escopo:* Os testes automatizados validam a camada MCP pública com fixtures sintéticas e respostas HTTP simuladas; não substituem a validação operacional dos conectores em produção no Loja3D e não constituem garantia absoluta de segurança.

---

## Certificações Hugging Face MCP Course

As certificações das **Unidades 1 (Fundamentos)** e **3 (Workflows Avançados)** já foram **conquistadas**:

- **Certificado da Unidade 3 (Commit):** https://huggingface.co/datasets/context-course/certificates/commit/e0048545be2ded928715b9a6e1f788a394c42e85
- *Nota sobre hospedagem:* A implantação pública de Spaces com SDK Gradio/Docker no Hugging Face retorna `402 Payment Required` em contas gratuitas (exige assinatura PRO). A demonstração local permanece gratuita e totalmente funcional.

| Tópico do Curso | Status | Evidência no Marketplace Hub MCP |
| --- | --- | --- |
| **Unidade 2 — Gradio MCP Server (`gradio[mcp]`, `launch(mcp_server=True)`)** | `VALIDADO` | [`app.py`](app.py) + [`tests/test_gradio_mcp.py`](tests/test_gradio_mcp.py) (`/gradio_api/mcp/sse`, `/gradio_api/mcp/schema`) |
| **Unidade 2 — `smolagents`, `HuggingFace.js`, `mcp-remote`, `ChatInterface`** | `IMPLEMENTADO` | [`examples/smolagents_client.py`](examples/smolagents_client.py), [`examples/huggingface_js_client.mjs`](examples/huggingface_js_client.mjs), [`examples/mcp.json`](examples/mcp.json), [`examples/gradio_chat_client.py`](examples/gradio_chat_client.py) |
| **Unidade 2 — Local Tiny Agents (Opcional)** | `DOCUMENTADO` | [`examples/tiny_agent/agent.json`](examples/tiny_agent/agent.json) + [`examples/tiny_agent/PROMPT.md`](examples/tiny_agent/PROMPT.md) |
| **Unidade 3 — Módulo 1: MCP Tools e Paginação em Grande Volume** | `VALIDADO` | 4 ferramentas somente leitura, `limit` 1..100, teste de 250 pedidos em [`tests/test_unit3_primitives.py`](tests/test_unit3_primitives.py) |
| **Unidade 3 — Módulo 2: MCP Prompts (`@mcp.prompt()`)** | `VALIDADO` | 6 prompts em [`marketplace_hub_mcp/core.py`](marketplace_hub_mcp/core.py), testados via `list_prompts`/`get_prompt` |
| **Unidade 3 — MCP Resources (`@mcp.resource()`)** | `VALIDADO` | `marketplace://channels`, `marketplace://capabilities`, `marketplace://policies` |
| **Unidade 3 — Módulos 2 e 3: Demo Orientada a Eventos** | `VALIDADO` | Demo sintética isolada em [`examples/event_workflow_demo.py`](examples/event_workflow_demo.py) |
| **Unidade 3 — Validação com Claude Code CLI** | `BLOQUEADO` | `claude` CLI não instalado localmente; fluxo das 3 primitivas validado via `ClientSession` oficial |
| **Unidade 3 — Análise Git / MCP Roots / Webhooks Reais / Slack** | `NÃO APLICÁVEL` | Fora do escopo comercial somente leitura |
| **Unidade 3 — Certificação Oficial** | `CONCLUÍDO` | Conquistada ([commit do certificado](https://huggingface.co/datasets/context-course/certificates/commit/e0048545be2ded928715b9a6e1f788a394c42e85)) |
