# kz-opendata-mcp

**English** · [Русский](README.ru.md) · [Қазақша](README.kk.md)

An [MCP](https://modelcontextprotocol.io) server for **[data.egov.kz](https://data.egov.kz)**, Kazakhstan's official open data portal (about 4,000 government datasets: schools, hospitals, pharmacies, budgets, prices, regions and more).

Connect it to Claude Desktop, Claude Code, Cursor or any other MCP client, and ask questions in plain language. The assistant finds the right dataset, reads its fields, and filters or aggregates the data itself.

> "How many schools are there in Arys, and what types are they?"
>
> The assistant calls `search_datasets("школ")`, then `get_dataset_info("mektepter_tizimi")`, then `aggregate_dataset(group_by="name7", filters={"name": "Арыс"})`, and answers: *39 schools. 22 are general secondary schools (ЖОМ), 9 are small-class primary schools (ШЖБМ), 5 are primary schools (БМ)…*, with a link to the source dataset.

**No API key needed.** The server uses the portal's public endpoints.

## Tools

| Tool | What it does |
|---|---|
| `search_datasets` | Searches the catalogue by keywords (in Russian, Kazakh or English). Returns dataset ids, titles, descriptions and tags. |
| `get_dataset_info` | Returns the title, description, owner agency, update date, versions, row count, and **field labels**. Field names on the portal are often opaque (`name1`, `name2`…), and the labels explain what they mean. |
| `query_dataset` | Reads rows with field filters, free-text search, paging, sorting and a field selection. Accepts a raw Elasticsearch query for advanced use, such as geo-distance. |
| `aggregate_dataset` | Computes `count`, `sum`, `avg`, `min` or `max`, optionally grouped by a field. Numbers stored as text (`"1 219"`, `"12,5"`) are parsed. |

## Installation

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) (`brew install uv`, or `pip install uv`).

### Claude Desktop

Open *Settings → Developer → Edit Config* and add the server to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "kz-opendata": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/<your-username>/kz-opendata-mcp", "kz-opendata-mcp"]
    }
  }
}
```

Then restart Claude Desktop. If Claude Desktop can't find `uvx`, replace it with the full path from `which uvx`.

> **macOS:** Claude Desktop can't read files in `~/Documents`, `~/Desktop` or `~/Downloads` (privacy protection), so a server installed there fails with `PermissionError: Operation not permitted`. Keep the source anywhere you like, but install it as a tool with `uv tool install --python 3.12 /path/to/kz-opendata-mcp` and use `~/.local/bin/kz-opendata-mcp` (as a full path) as the `command`.

### Claude Code

```bash
claude mcp add kz-opendata -- uvx --from git+https://github.com/<your-username>/kz-opendata-mcp kz-opendata-mcp
```

### Cursor

Add the same block as for Claude Desktop to `~/.cursor/mcp.json`.

### From source

```bash
git clone https://github.com/<your-username>/kz-opendata-mcp
cd kz-opendata-mcp
uv venv && uv pip install -e ".[dev]"
.venv/bin/kz-opendata-mcp            # stdio server
npx @modelcontextprotocol/inspector .venv/bin/kz-opendata-mcp   # try it in the browser
```

## Example questions

- "Find datasets about pharmacies in Astana and show me 10 of them."
- "Which districts of Turkistan region have the most schools?"
- "What is the average number of pupils per school in Arys?"
- "Find datasets about the state budget. Which agency publishes them, and when were they last updated?"
- "Мектептер туралы деректер жинағын тауып, аудандар бойынша санын көрсет."

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `EGOV_BASE_URL` | `https://data.egov.kz` | Portal address |
| `EGOV_TIMEOUT` | `30` | HTTP timeout in seconds |

## How it works

The server uses four public parts of the portal:

- `/datasets/search?text=…`: the catalogue search page (HTML)
- `/datasets/view?index=…`: the dataset page, which lists the available versions (HTML)
- `/meta/{dataset}/{version}`: metadata and field labels in Kazakh, Russian and English (JSON)
- `/api/detailed/{dataset}/{version}?source={…}`: rows, using an Elasticsearch 1.x query (JSON)

`/api/v4/…` requires a personal API key, and the server doesn't need it.

Limitations:

- The portal stores most values as text, so the portal itself can't compute sums or averages. `aggregate_dataset` pages through up to 20,000 matching rows and computes the result locally. It reports `truncated: true` if there were more.
- Many datasets haven't been updated for years. The `modified` field in `get_dataset_info` shows when each was last changed.
- Field filters use full-text matching, so `{"name": "Арыс"}` also matches "Арыс қаласы".

## Development

```bash
uv venv && uv pip install -e ".[dev]"
pytest              # offline tests (HTTP is mocked)
pytest -m live      # smoke test against the real portal
ruff check . && ruff format --check .
```

## Ideas for the roadmap

- [ ] Publish to PyPI so `uvx kz-opendata-mcp` works
- [ ] MCP resources for categories and government agencies
- [ ] Results cache
- [ ] Geo-search helper ("pharmacies within 1 km of a point")
- [ ] Optional `/api/v4` support with an API key
- [ ] Integration with other KZ sources (stat.gov.kz, adilet.zan.kz)

## License

MIT. The data belongs to its publishers on data.egov.kz. This project is not affiliated with the Government of the Republic of Kazakhstan.
