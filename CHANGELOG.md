# Changelog

## v0.2.0 (2026-11-28)

- Remote mode: `kz-opendata-mcp --transport http` serves streamable HTTP at `/mcp` (stateless, JSON responses), plus `GET /health`.
- Dockerfile and `render.yaml` for free hosting on Render.
- Published to PyPI: `uvx kz-opendata-mcp`.
- `server.json` for the official MCP Registry.
- Tool descriptions steer assistants to data.egov.kz instead of web search.
- Fix: the shared HTTP client is no longer closed by a per-session hook, which could break parallel HTTP requests.

## v0.1.0 (2026-11-28)

First release.

- Four MCP tools: `search_datasets`, `get_dataset_info`, `query_dataset`, `aggregate_dataset`.
- Works with the public endpoints of data.egov.kz, no API key needed.
- Field labels and titles in Russian, Kazakh and English.
- Client-side aggregation (count, sum, avg, min, max), because the portal stores numbers as text.
- README in English, Russian and Kazakh, with setup for Claude Desktop, Claude Code and Cursor.
