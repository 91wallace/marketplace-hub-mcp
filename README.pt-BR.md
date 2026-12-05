# Marketplace Hub MCP

Servidor **FastMCP** open source, somente leitura, para integrações com **Shopee** e **TikTok Shop**, com suporte aos modos **DEMO** (dados sintéticos offline) e **LIVE**, transportes **stdio** e **Streamable HTTP**, e interface **Gradio**.

Derivado dos conectores comerciais de produção do **Loja3D**, uma aplicação real de gerenciamento de e-commerce multicanal. As integrações com as APIs oficiais da Shopee e do TikTok Shop são validadas operacionalmente no uso diário em produção; este repositório empacota uma camada MCP limpa, somente leitura e auditada em segurança para agentes de IA, portfólio profissional e o [Hugging Face MCP Course](https://huggingface.co/learn/mcp-course/unit0/introduction).

- **Repositório GitHub:** https://github.com/91wallace/marketplace-hub-mcp
- **Licença:** Apache 2.0 ([`LICENSE`](LICENSE))
- **Política de Segurança:** [`SECURITY.md`](SECURITY.md)

## Ferramentas e Prompts MCP

### Ferramentas (somente leitura)

| Ferramenta | Finalidade |
| --- | --- |
| `list_marketplaces` | Canais disponíveis, capacidades e modo efetivo (`demo` ou `live`) |
| `list_orders` | Pedidos mínimos paginados |
| `get_sales_summary` | Soma estimada de vendas brutas (pedidos pagos/concluídos) em todas as páginas |
| `get_inventory` | Saldo por SKU e armazém (`null` significa desconhecido) |

### Prompts e Resources MCP

- **Prompts (6):** `sales_analysis_prompt`, `inventory_audit_prompt`, `daily_sales_report`, `inventory_review`, `pending_orders_review`, `marketplace_comparison`.
- **Resources (3, estáticos e seguros):** `marketplace://channels`, `marketplace://capabilities`, `marketplace://policies`.
- **Suporte por transporte:** FastMCP (`stdio`, `Streamable HTTP /mcp`) suporta Tools, Resources e Prompts; Gradio MCP nativo (`SSE /gradio_api/mcp/sse`) suporta Tools e `/gradio_api/mcp/schema`.

## Instalação e Execução Local

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m marketplace_hub_mcp
```

- **Clientes MCP (`stdio` e `mcp-remote`):** [`examples/claude_desktop.json`](examples/claude_desktop.json), [`examples/cursor.json`](examples/cursor.json), [`examples/mcp.json`](examples/mcp.json) e [`examples/config.json`](examples/config.json).
- **Cliente Conversacional (`ChatInterface` + `smolagents`):** [`examples/gradio_chat_client.py`](examples/gradio_chat_client.py).
- **Demo Isolada de Eventos (Unidade 3):** [`examples/event_workflow_demo.py`](examples/event_workflow_demo.py).
- **Servidor MCP Nativo do Gradio (`app.py`, SDK Gradio):** execute `python app.py`. A interface fica em `http://localhost:7860/`, o endpoint SSE em `/gradio_api/mcp/sse` e o schema em `/gradio_api/mcp/schema` (sempre em modo DEMO). Exemplos de clientes SSE em [`examples/smolagents_client.py`](examples/smolagents_client.py) e [`examples/huggingface_js_client.mjs`](examples/huggingface_js_client.mjs).
- **Streamable HTTP + Gradio (`space.py`, FastMCP):** execute `python space.py`. A página inicial (`/`) redireciona para `/demo/` (Gradio) e o endpoint MCP fica em `http://localhost:7860/mcp`, sempre forçando o modo DEMO (`force_demo=True`).

- **Tiny Agents e Inferência Local (Opcional):** [`examples/tiny_agent/agent.json`](examples/tiny_agent/agent.json) e [`examples/tiny_agent/PROMPT.md`](examples/tiny_agent/PROMPT.md) permitem apontar `endpointUrl` para um servidor local compatível com OpenAI (como o **Lemonade Server** ou outro runner local) para processar dados comerciais localmente sem envio a provedores externos. Funcionalidade estritamente opcional, sem dependências de hardware AMD, sem modelos pesados, sem Desktop Commander e sem acesso ao sistema de arquivos.
- **Integrações testadas vs. documentadas:** os testes automatizados (`pytest`) validam o núcleo, `stdio`, `Streamable HTTP`, Gradio `SSE` + `/schema` e a estrutura de `examples/tiny_agent/agent.json`; a execução com Lemonade Server / LLM local é uma **configuração documentada** (não executada em CI).

## Modos DEMO e LIVE

- **DEMO (`DEMO_MODE=true`, padrão):** utiliza exclusivamente fixtures sintéticas offline, sem credenciais, banco de dados ou acesso externo.
- **LIVE (`DEMO_MODE=false`):** conecta-se às APIs oficiais da Shopee e TikTok Shop via variáveis de ambiente ou `.env` local (veja [`.env.example`](.env.example)). A renovação de tokens OAuth é externa ao servidor.

## Alinhamento com o Hugging Face MCP Course

- **Inscrição:** https://huggingface.co/mcp-course
- **Unidade 1 (Fundamentos):** Quiz oficial em https://huggingface.co/spaces/mcp-course/unit_1_quiz
- **Unidade 2 (Building the Gradio MCP Server):** [`app.py`](app.py) com `gradio[mcp]` e `launch(mcp_server=True)` expondo as 4 ferramentas de marketplace (`list_marketplaces`, `list_orders`, `get_sales_summary`, `get_inventory`) em `/gradio_api/mcp/sse` e `/gradio_api/mcp/schema` (substituindo o exemplo didático de TextBlob/análise de sentimentos), clientes [`examples/smolagents_client.py`](examples/smolagents_client.py) e [`examples/huggingface_js_client.mjs`](examples/huggingface_js_client.mjs), configuração opcional de **Local Tiny Agents** em [`examples/tiny_agent/`](examples/tiny_agent/agent.json), e preservação do FastMCP Streamable HTTP em [`space.py`](space.py).
- **Unidade 3 (Workflows Avançados):** Ferramentas tipadas + Prompts MCP + CI/CD no GitHub Actions. Quiz oficial de conclusão em https://huggingface.co/spaces/mcp-course/unit_3_quiz

## Verificações de Qualidade e Segurança

- `python -m pytest -q` — 20 testes automatizados aprovados
- `ruff check .` — sem erros de lint
- `pip-audit -r requirements.txt` — sem vulnerabilidades conhecidas
- `gitleaks` — sem vazamentos detectados

## Extensibilidade Futura

O registro modular de provedores em [`marketplace_hub_mcp/core.py`](marketplace_hub_mcp/core.py) permite adicionar novos marketplaces (como Mercado Livre, Amazon e Shein) sem alterar a interface das ferramentas MCP.
