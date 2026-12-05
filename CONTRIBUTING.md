# Contributing

Use synthetic fixtures only. Keep the four MCP tools read-only and the Space DEMO-only. Add a provider through the registry in `core.py`, with normalized schemas and tests. Run `pytest`, `ruff check .`, `pip-audit -r requirements.txt`, and a secret scan before proposing changes. Never commit `.env`, commercial IDs, buyer data, caches or raw API responses.
