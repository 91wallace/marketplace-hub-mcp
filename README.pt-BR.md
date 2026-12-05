# Marketplace Hub MCP

Servidor FastMCP somente leitura para demonstrar pedidos, vendas estimadas e estoque da Shopee e TikTok Shop. O modo DEMO funciona sem rede, banco ou credenciais. O Space público sempre usa dados sintéticos.

## Instalação

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m marketplace_hub_mcp
```

Configure Claude Desktop ou Cursor no Windows com o executável Python da `.venv`, argumentos `-m marketplace_hub_mcp` e `DEMO_MODE=true`. O exemplo JSON completo está no README em inglês. Para HTTP, execute `python space.py`; a página inicial abre a demonstração Gradio, e o endpoint MCP é `http://localhost:7860/mcp`.

| Ferramenta | Resultado |
| --- | --- |
| `list_marketplaces` | Canais, capacidades e modo |
| `list_orders` | Pedidos mínimos paginados |
| `get_sales_summary` | Soma estimada de todas as páginas |
| `get_inventory` | Saldo por SKU e armazém; `null` significa desconhecido |

Reproduza a demonstração com `python -c "from marketplace_hub_mcp.demo import DemoProvider; print(DemoProvider('shopee').orders(None,None,None,2))"`.

Para LIVE, defina `DEMO_MODE=false`, `LIVE_CHANNEL=shopee`, `tiktok_shop` ou ambos separados por vírgula, e todas as variáveis dos canais habilitados. Cada canal representa uma loja. A autorização e renovação de tokens são externas ao servidor. Cancelados, reembolsados e não pagos são excluídos das vendas estimadas; reembolsos parciais não são deduzidos. Valores ausentes permanecem desconhecidos e são contados à parte. Há totais por canal e consolidados por moeda. Estoques de canais podem compartilhar unidades físicas.

LIVE ainda requer homologação com uma loja de testes. O estoque Shopee consulta modelos e armazéns; campos ausentes continuam desconhecidos. A consulta Shopee divide períodos em janelas de 15 dias. O fluxo TikTok usa paginação da API. Execute `python -m pytest -q`, `ruff check .` e `pip-audit -r requirements.txt` para as verificações locais.

## Arquitetura e publicação

O FastMCP e o Gradio chamam a mesma lógica de ferramentas; um registro escolhe os provedores DEMO ou LIVE. As ferramentas aceitam `channel`; pedidos e resumo aceitam `start_date` e `end_date`; pedidos e estoque aceitam `cursor` e `limit` de 1 a 100; estoque aceita `sku`. Cursores são opacos. Para publicar, crie um Docker Space e envie este projeto após revisão. O endpoint remoto será `https://<owner>-<space>.hf.space/mcp`. O Space permanece sintético mesmo com variáveis LIVE presentes. Consulte no README inglês o mapa das atividades do [MCP Course](https://huggingface.co/learn/mcp-course/unit0/introduction). A implantação e a submissão ao curso ainda não foram realizadas.
