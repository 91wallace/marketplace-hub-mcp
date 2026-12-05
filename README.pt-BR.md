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

### Prompts MCP

| Prompt | Finalidade |
| --- | --- |
| `sales_analysis_prompt` | Orienta assistentes de IA na análise de vendas por moeda usando `list_marketplaces`, `get_sales_summary` e `list_orders` |
| `inventory_audit_prompt` | Orienta assistentes de IA na auditoria de estoque usando `list_marketplaces` e `get_inventory` sem somar estoques físicos compartilhados |

## Instalação e Execução Local

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m marketplace_hub_mcp
```

- **Clientes MCP (stdio):** consulte [`examples/claude_desktop.json`](examples/claude_desktop.json) e [`examples/cursor.json`](examples/cursor.json).
- **Streamable HTTP + Gradio:** execute `python space.py`. A página inicial (`/`) redireciona para `/demo/` (Gradio) e o endpoint MCP fica em `http://localhost:7860/mcp`, sempre forçando o modo DEMO (`force_demo=True`).

## Modos DEMO e LIVE

- **DEMO (`DEMO_MODE=true`, padrão):** utiliza exclusivamente fixtures sintéticas offline, sem credenciais, banco de dados ou acesso externo.
- **LIVE (`DEMO_MODE=false`):** conecta-se às APIs oficiais da Shopee e TikTok Shop via variáveis de ambiente ou `.env` local (veja [`.env.example`](.env.example)). A renovação de tokens OAuth é externa ao servidor.

## Alinhamento com o Hugging Face MCP Course

- **Inscrição:** https://huggingface.co/mcp-course
- **Unidade 1 (Certificado de Fundamentos):** Quiz oficial em https://huggingface.co/spaces/mcp-course/unit_1_quiz
- **Unidade 2 (Aplicação End-to-End):** Interface Gradio (`/demo/`), servidor FastMCP (`/mcp`), exemplos de clientes e empacotamento Docker (`Dockerfile`, porta `7860`). *Nota: a hospedagem de Docker/Gradio Spaces no Hugging Face exige assinatura PRO.*
- **Unidade 3 (Workflows Avançados):** Ferramentas tipadas + Prompts MCP + CI/CD no GitHub Actions. Quiz oficial de conclusão em https://huggingface.co/spaces/mcp-course/unit_3_quiz

## Verificações de Qualidade e Segurança

- `python -m pytest -q` — 20 testes automatizados aprovados
- `ruff check .` — sem erros de lint
- `pip-audit -r requirements.txt` — sem vulnerabilidades conhecidas
- `gitleaks` — sem vazamentos detectados

## Extensibilidade Futura

O registro modular de provedores em [`marketplace_hub_mcp/core.py`](marketplace_hub_mcp/core.py) permite adicionar novos marketplaces (como Mercado Livre, Amazon e Shein) sem alterar a interface das ferramentas MCP.
