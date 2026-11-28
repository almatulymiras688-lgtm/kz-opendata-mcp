import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
import respx
from mcp.server.mcpserver.exceptions import ToolError

from kz_opendata_mcp import server
from kz_opendata_mcp.client import EgovClient
from kz_opendata_mcp.server import mcp, to_number

FIX = Path(__file__).parent / "fixtures"
BASE = "https://data.egov.kz"

SCHOOLS = [
    {
        "_index": "mektepter_tizimi",
        "_type": "v1",
        "_id": str(i),
        "name": district,
        "name2": f"Школа {i}",
        "name6": n,
    }
    for i, (district, n) in enumerate(
        [("Арыс", "1 219"), ("Арыс", "834"), ("Сайрам", "500"), ("Сайрам", "н/д"), ("Арыс", "947")]
    )
]


@pytest.fixture(autouse=True)
async def fresh_client():
    server.set_client(EgovClient())
    yield
    await server.get_client().aclose()
    server.set_client(None)


def _source(call) -> dict:
    return json.loads(parse_qs(urlparse(str(call.request.url)).query)["source"][0])


def _detailed_paged(request):
    src = json.loads(parse_qs(urlparse(str(request.url)).query)["source"][0])
    start, size = src.get("from", 0), src.get("size", 10)
    return respx.MockResponse(200, json={"totalCount": len(SCHOOLS), "data": SCHOOLS[start : start + size]})


async def call(name: str, **args):
    result = await mcp.call_tool(name, args)
    assert not result.is_error, result.content
    return result.structured_content or json.loads(result.content[0].text)


async def test_tools_are_listed():
    names = {t.name for t in await mcp.list_tools()}
    assert names == {"search_datasets", "get_dataset_info", "query_dataset", "aggregate_dataset"}


@respx.mock
async def test_search_datasets():
    respx.get(f"{BASE}/datasets/search").respond(200, text=(FIX / "search.html").read_text())
    out = await call("search_datasets", query="школ")
    assert out["last_page"] == 7
    assert out["datasets"][1]["index"] == "mektepter_tizimi"
    assert out["hint"] is None


@respx.mock
async def test_search_datasets_empty_gives_hint():
    respx.get(f"{BASE}/datasets/search").respond(200, text=(FIX / "search_empty.html").read_text())
    out = await call("search_datasets", query="zzz")
    assert out["datasets"] == [] and out["hint"]


@respx.mock
async def test_get_dataset_info_uses_latest_version_and_labels():
    respx.get(f"{BASE}/datasets/view").respond(200, text=(FIX / "view.html").read_text())
    meta = respx.get(f"{BASE}/meta/mektepter_tizimi/v10").respond(200, text=(FIX / "meta.json").read_text())
    count = respx.get(f"{BASE}/api/detailed/mektepter_tizimi/v10").respond(
        200, json={"totalCount": 1040, "data": []}
    )
    out = await call("get_dataset_info", dataset="mektepter_tizimi")
    assert meta.called
    assert _source(count.calls.last) == {"size": 1}  # the portal reports totalCount=0 for size 0
    assert out["version"] == "v10"
    assert out["versions"] == ["v1", "v2", "v9", "v10"]
    assert out["title"] == "Список школ"
    assert out["row_count"] == 1040
    assert {"name": "name6", "label": "численность учеников (человек)", "type": "string"} in out["fields"]
    assert out["keywords"] == ["мектеп", "школы"]


@respx.mock
async def test_get_dataset_info_kazakh_and_english_fallback():
    respx.get(f"{BASE}/datasets/view").respond(200, text="")
    respx.get(f"{BASE}/meta/mektepter_tizimi/v1").respond(200, text=(FIX / "meta.json").read_text())
    respx.get(f"{BASE}/api/detailed/mektepter_tizimi/v1").respond(200, json={"totalCount": 5, "data": []})
    kk = await call("get_dataset_info", dataset="mektepter_tizimi", lang="kk")
    assert kk["version"] == "v1" and kk["title"] == "Мектептер тізімі"
    en = await call("get_dataset_info", dataset="mektepter_tizimi", lang="en")
    assert en["title"] == "Список школ"  # nameEn is empty -> falls back to Russian


@respx.mock
async def test_query_dataset_builds_filters_and_strips_internal_fields():
    route = respx.get(f"{BASE}/api/detailed/mektepter_tizimi/v1").respond(
        200, json={"totalCount": 3, "data": SCHOOLS[:2]}
    )
    out = await call(
        "query_dataset",
        dataset="mektepter_tizimi",
        version="v1",
        filters={"name": "Арыс", "name7": ["ЖОМ", "БМ"]},
        text="Аль-Фараби",
        fields=["name2", "name6"],
        limit=2,
        sort_by="name6",
        sort_order="desc",
    )
    src = _source(route.calls.last)
    assert src["size"] == 2 and src["from"] == 0
    assert src["sort"] == [{"name6": {"order": "desc"}}]
    must = src["query"]["bool"]["must"]
    assert must[0] == {"match": {"name": {"query": "Арыс", "operator": "and"}}}
    assert len(must[1]["bool"]["should"]) == 2
    assert must[2] == {"match": {"_all": {"query": "Аль-Фараби", "operator": "and"}}}
    assert out["rows"] == [{"name2": "Школа 0", "name6": "1 219"}, {"name2": "Школа 1", "name6": "834"}]
    assert out["total_matches"] == 3 and out["has_more"] is True


@respx.mock
async def test_query_dataset_caps_limit_and_passes_raw_query():
    route = respx.get(f"{BASE}/api/detailed/ds/v1").respond(200, json={"totalCount": 0, "data": []})
    raw = {
        "filtered": {
            "filter": {"geo_distance": {"distance": "1km", "geoposition": {"lat": 51.1, "lon": 71.4}}}
        }
    }
    await call("query_dataset", dataset="ds", version="v1", limit=100000, es_query=raw, filters={"x": "y"})
    src = _source(route.calls.last)
    assert src["size"] == server.MAX_ROWS
    assert src["query"] == raw


@respx.mock
async def test_query_dataset_error_is_tool_error():
    respx.get(f"{BASE}/api/detailed/nope/v1").respond(
        404, json={"error": "IndexMissingException[[nope] missing]"}
    )
    with pytest.raises(ToolError, match="not found"):
        await mcp.call_tool("query_dataset", {"dataset": "nope", "version": "v1"})


@respx.mock
async def test_aggregate_count_by_group_with_paging(monkeypatch):
    monkeypatch.setattr(server, "SCAN_PAGE", 2)
    route = respx.get(f"{BASE}/api/detailed/mektepter_tizimi/v1").mock(side_effect=_detailed_paged)
    out = await call("aggregate_dataset", dataset="mektepter_tizimi", version="v1", group_by="name")
    assert route.call_count == 3
    assert out["rows_scanned"] == 5 and out["truncated"] is False
    assert out["groups"] == [
        {"group": "Арыс", "rows": 3, "value": 3},
        {"group": "Сайрам", "rows": 2, "value": 2},
    ]


@respx.mock
async def test_aggregate_sum_and_avg_parse_text_numbers():
    respx.get(f"{BASE}/api/detailed/mektepter_tizimi/v1").mock(side_effect=_detailed_paged)
    out = await call(
        "aggregate_dataset",
        dataset="mektepter_tizimi",
        version="v1",
        group_by="name",
        metric="sum",
        metric_field="name6",
    )
    assert out["groups"][0] == {"group": "Арыс", "rows": 3, "value": 3000.0}
    assert out["groups"][1] == {"group": "Сайрам", "rows": 2, "value": 500.0}
    assert out["non_numeric_values_skipped"] == 1

    avg = await call(
        "aggregate_dataset", dataset="mektepter_tizimi", version="v1", metric="avg", metric_field="name6"
    )
    assert avg["value"] == 875.0  # (1219 + 834 + 500 + 947) / 4
    assert "groups" not in avg


async def test_aggregate_requires_metric_field():
    with pytest.raises(ToolError, match="needs metric_field"):
        await mcp.call_tool("aggregate_dataset", {"dataset": "x", "version": "v1", "metric": "sum"})


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("1 219", 1219.0),
        ("12,5", 12.5),
        ("84.3%", 84.3),
        (7, 7.0),
        ("-3", -3.0),
        ("н/д", None),
        ("", None),
        (None, None),
    ],
)
def test_to_number(raw, expected):
    assert to_number(raw) == expected
