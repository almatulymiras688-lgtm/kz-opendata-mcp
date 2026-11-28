"""MCP server exposing Kazakhstan's open data portal (data.egov.kz) to AI assistants."""

from __future__ import annotations

import argparse
import os
import re
from collections import defaultdict
from typing import Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from starlette.requests import Request
from starlette.responses import JSONResponse

from . import __version__
from .client import BASE_URL, EgovClient, EgovError

Lang = Literal["ru", "kk", "en"]
Metric = Literal["count", "sum", "avg", "min", "max"]

MAX_ROWS = 500  # rows returned to the model by query_dataset
MAX_SCAN_ROWS = 20_000  # rows scanned client-side by aggregate_dataset
SCAN_PAGE = 1_000

INSTRUCTIONS = """\
Tools for Kazakhstan's official open data portal data.egov.kz (≈4000 datasets from
government agencies: schools, hospitals, pharmacies, budgets, prices, regions, crime…).
For questions about Kazakhstan's schools, hospitals, regions, budgets and other public
statistics, prefer these tools over web search: they return primary government data.

Typical workflow:
1. search_datasets — find datasets by keywords (Russian or Kazakh keywords work best).
2. get_dataset_info — read the fields of a dataset; field names are often opaque
   (name1, name2, …), so ALWAYS read the labels before filtering.
3. query_dataset — read rows, filter by field values or free text.
4. aggregate_dataset — counts / sums / averages, optionally grouped by a field.

Always cite the dataset URL you used. Many datasets are old (2015–2018) — mention the
modification date when it matters.
"""

_client: EgovClient | None = None


def get_client() -> EgovClient:
    global _client
    if _client is None:
        _client = EgovClient(
            base_url=os.environ.get("EGOV_BASE_URL", BASE_URL),
            timeout=float(os.environ.get("EGOV_TIMEOUT", "30")),
        )
    return _client


def set_client(client: EgovClient | None) -> None:
    """Swap the HTTP client (used by tests)."""
    global _client
    _client = client


mcp = MCPServer(
    name="kz-opendata",
    title="Kazakhstan Open Data (data.egov.kz)",
    instructions=INSTRUCTIONS,
    website_url="https://data.egov.kz",
    version=__version__,
)
# The shared HTTP client lives for the whole process. It is not closed in a lifespan
# hook because in stateless HTTP mode every request runs its own session, and closing
# the client there would break requests running in parallel.


@mcp.custom_route("/health", methods=["GET"], include_in_schema=False)
async def health(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "server": "kz-opendata", "version": __version__})


async def _call(coro: Any) -> Any:
    try:
        return await coro
    except EgovError as e:
        raise ToolError(str(e)) from e


async def _resolve_version(dataset: str, version: str | None) -> str:
    if version:
        return version
    return await _call(get_client().latest_version(dataset))


def _dataset_url(dataset: str) -> str:
    return f"{BASE_URL}/datasets/view?index={dataset}"


def _build_query(filters: dict[str, Any] | None, text: str | None) -> dict[str, Any] | None:
    must: list[dict[str, Any]] = []
    for name, value in (filters or {}).items():
        values = value if isinstance(value, list) else [value]
        values = [str(v) for v in values if v is not None and str(v) != ""]
        if not values:
            continue
        if len(values) == 1:
            must.append({"match": {name: {"query": values[0], "operator": "and"}}})
        else:
            must.append(
                {"bool": {"should": [{"match": {name: {"query": v, "operator": "and"}}} for v in values]}}
            )
    if text:
        must.append({"match": {"_all": {"query": text, "operator": "and"}}})
    return {"bool": {"must": must}} if must else None


def _strip_row(row: dict[str, Any], fields: list[str] | None) -> dict[str, Any]:
    clean = {k: v for k, v in row.items() if not k.startswith("_")}
    if fields:
        clean = {k: clean.get(k) for k in fields}
    return clean


_NUM_RE = re.compile(r"-?\d+(?:[.,]\d+)?")


def to_number(value: Any) -> float | None:
    """Parse numbers stored as strings on the portal ("1 219", "12,5", "84.3%")."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).replace(" ", "").replace(" ", "")
    m = _NUM_RE.fullmatch(s.rstrip("%"))
    return float(m.group(0).replace(",", ".")) if m else None


@mcp.tool(title="Search datasets")
async def search_datasets(query: str, page: int = 1, lang: Lang = "ru") -> dict[str, Any]:
    """Search Kazakhstan's official open data portal data.egov.kz (~4000 government datasets).

    Use this, rather than web search, for any factual question about Kazakhstan that
    official data could answer: schools, hospitals, pharmacies, kindergartens, budgets,
    prices, population, transport, crime, regions and cities (Астана, Алматы, Шымкент,
    Арыс, областям/районам…). Questions may be in Russian, Kazakh or English.

    Args:
        query: Keywords, e.g. "школы", "аптеки Астана", "бюджет", "мектеп". Russian and
            Kazakh keywords work best; short word stems ("школ") match more.
        page: Results page (10 datasets per page), starting at 1.
        lang: Language of titles/descriptions: "ru", "kk" (Kazakh) or "en".

    Returns dataset ids ("index") to pass to get_dataset_info / query_dataset.
    """
    hits, last_page = await _call(get_client().search(query, page=max(1, page), lang=lang))
    return {
        "query": query,
        "page": page,
        "last_page": last_page,
        "datasets": [
            {
                "index": h.index,
                "title": h.title,
                "description": h.description,
                "tags": h.tags,
                "date": h.date,
                "url": h.url,
            }
            for h in hits
        ],
        "hint": "No datasets found; try a shorter word stem or another language." if not hits else None,
    }


@mcp.tool(title="Dataset fields and metadata")
async def get_dataset_info(dataset: str, version: str | None = None, lang: Lang = "ru") -> dict[str, Any]:
    """Describe a dataset: title, description, owner, update date, versions and its fields.

    Field names are often opaque (name1, name2…) — use the returned labels to understand
    what each field means before filtering or aggregating.

    Args:
        dataset: Dataset index from search_datasets, e.g. "mektepter_tizimi".
        version: Dataset version ("v1", "v2", …). Defaults to the latest one.
        lang: Language of labels: "ru", "kk" or "en".
    """
    client = get_client()
    versions = await _call(client.versions(dataset))
    version = version or (versions[-1] if versions else "v1")
    meta = await _call(client.meta(dataset, version))
    suffix = {"ru": "Ru", "kk": "Kk", "en": "En"}[lang]

    def pick(prefix: str, src: dict[str, Any] = meta) -> str:
        return src.get(prefix + suffix) or src.get(prefix + "Ru") or src.get(prefix + "Kk") or ""

    # Note: the portal answers {"size": 0} with totalCount 0, so ask for one row.
    count = await _call(client.query(dataset, version, {"size": 1}))
    fields = [
        {"name": name, "label": pick("label", spec), "type": spec.get("type", "")}
        for name, spec in (meta.get("fields") or {}).items()
    ]
    owner = meta.get("owner") or {}
    return {
        "dataset": dataset,
        "version": version,
        "versions": versions,
        "title": pick("name"),
        "description": pick("description"),
        "owner": pick("fullname", owner) if isinstance(owner, dict) else "",
        "modified": meta.get("modifiedDate"),
        "keywords": [k.strip() for k in meta.get("keywords") or []],
        "row_count": count.get("totalCount"),
        "fields": fields,
        "url": _dataset_url(dataset),
    }


@mcp.tool(title="Query dataset rows")
async def query_dataset(
    dataset: str,
    version: str | None = None,
    filters: dict[str, str | list[str]] | None = None,
    text: str | None = None,
    fields: list[str] | None = None,
    limit: int = 20,
    offset: int = 0,
    sort_by: str | None = None,
    sort_order: Literal["asc", "desc"] = "asc",
    es_query: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Read rows of a dataset, optionally filtered.

    Args:
        dataset: Dataset index, e.g. "mektepter_tizimi".
        version: Version ("v1"…). Defaults to the latest.
        filters: Field → value (full-text match on that field, all words must match),
            e.g. {"name": "Арыс"}. A list of values means "any of them".
        text: Free-text search across all fields.
        fields: Only return these fields (default: all).
        limit: Rows to return (1–500).
        offset: Rows to skip, for paging.
        sort_by: Field to sort by (sorting is lexical for text fields).
        sort_order: "asc" or "desc".
        es_query: Advanced: a raw Elasticsearch 1.x "query" object; replaces filters/text.
    """
    version = await _resolve_version(dataset, version)
    limit = max(1, min(limit, MAX_ROWS))
    source: dict[str, Any] = {"size": limit, "from": max(0, offset)}
    query = es_query or _build_query(filters, text)
    if query:
        source["query"] = query
    if sort_by:
        source["sort"] = [{sort_by: {"order": sort_order}}]
    result = await _call(get_client().query(dataset, version, source))
    rows = [_strip_row(r, fields) for r in result.get("data", [])]
    total = result.get("totalCount", len(rows))
    return {
        "dataset": dataset,
        "version": version,
        "total_matches": total,
        "returned": len(rows),
        "offset": offset,
        "has_more": offset + len(rows) < total,
        "rows": rows,
        "url": _dataset_url(dataset),
    }


@mcp.tool(title="Aggregate dataset")
async def aggregate_dataset(
    dataset: str,
    version: str | None = None,
    group_by: str | None = None,
    metric: Metric = "count",
    metric_field: str | None = None,
    filters: dict[str, str | list[str]] | None = None,
    text: str | None = None,
    top: int = 30,
) -> dict[str, Any]:
    """Count rows or compute sum/avg/min/max of a numeric field, optionally per group.

    Answers questions like "how many schools per district" (group_by="name",
    metric="count") or "average number of students" (metric="avg", metric_field="name6").
    Values stored as text ("1 219", "12,5") are parsed as numbers; non-numeric values
    are skipped and reported. Groups use exact field values.

    Args:
        dataset: Dataset index.
        version: Version. Defaults to the latest.
        group_by: Field to group by (optional).
        metric: "count", "sum", "avg", "min" or "max".
        metric_field: Numeric field for sum/avg/min/max.
        filters: Same as in query_dataset.
        text: Free-text filter across all fields.
        top: Max number of groups to return, largest first.
    """
    if metric != "count" and not metric_field:
        raise ToolError(f"metric={metric!r} needs metric_field")
    version = await _resolve_version(dataset, version)
    client = get_client()
    query = _build_query(filters, text)

    scanned = 0
    total = None
    skipped = 0
    groups: dict[str, list[float]] = defaultdict(list)
    counts: dict[str, int] = defaultdict(int)
    while total is None or (scanned < total and scanned < MAX_SCAN_ROWS):
        source: dict[str, Any] = {"size": SCAN_PAGE, "from": scanned}
        if query:
            source["query"] = query
        result = await _call(client.query(dataset, version, source))
        total = result.get("totalCount", 0)
        batch = result.get("data", [])
        if not batch:
            break
        for row in batch:
            key = str(row.get(group_by, "")).strip() if group_by else "_all"
            counts[key] += 1
            if metric_field:
                num = to_number(row.get(metric_field))
                if num is None:
                    skipped += 1
                else:
                    groups[key].append(num)
        scanned += len(batch)

    def compute(key: str) -> float | int | None:
        if metric == "count":
            return counts[key]
        vals = groups.get(key) or []
        if not vals:
            return None
        if metric == "sum":
            return round(sum(vals), 4)
        if metric == "avg":
            return round(sum(vals) / len(vals), 4)
        return min(vals) if metric == "min" else max(vals)

    rows = [{"group": k, "rows": counts[k], "value": compute(k)} for k in counts]
    rows.sort(key=lambda r: (r["value"] is None, -(r["value"] or 0)))
    out: dict[str, Any] = {
        "dataset": dataset,
        "version": version,
        "metric": metric,
        "metric_field": metric_field,
        "rows_matched": total or 0,
        "rows_scanned": scanned,
        "truncated": bool(total and scanned < total),
        "non_numeric_values_skipped": skipped if metric_field else None,
        "url": _dataset_url(dataset),
    }
    if group_by:
        out["group_by"] = group_by
        out["groups_total"] = len(rows)
        out["groups"] = rows[: max(1, top)]
    else:
        out["value"] = rows[0]["value"] if rows else (0 if metric == "count" else None)
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="kz-opendata-mcp", description="MCP server for Kazakhstan's open data portal data.egov.kz"
    )
    parser.add_argument(
        "--transport",
        choices=["stdio", "http"],
        default=os.environ.get("MCP_TRANSPORT", "stdio"),
        help="stdio (default, for Claude Desktop/Cursor) or http (streamable HTTP, for remote use)",
    )
    parser.add_argument(
        "--host", default=os.environ.get("HOST", "127.0.0.1"), help="HTTP host (default 127.0.0.1)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8000")),
        help="HTTP port (default 8000, or $PORT)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    if args.transport == "stdio":
        mcp.run()
    else:
        # Stateless + JSON responses: every request stands alone, so the server scales
        # horizontally and works behind simple hosting proxies. Endpoint: /mcp
        mcp.run("streamable-http", host=args.host, port=args.port, stateless_http=True, json_response=True)


if __name__ == "__main__":
    main()
