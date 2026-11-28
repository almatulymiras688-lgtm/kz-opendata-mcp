import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
import respx

from kz_opendata_mcp.client import EgovClient, EgovError, parse_search_page, parse_versions

FIX = Path(__file__).parent / "fixtures"
BASE = "https://data.egov.kz"


def test_parse_search_page():
    hits, last = parse_search_page((FIX / "search.html").read_text())
    assert last == 7
    assert [h.index for h in hits] == ["teachers123", "mektepter_tizimi"]
    assert hits[0].title.startswith("Статистические данные")
    assert hits[0].tags == ["учителя", "вакансии"]
    assert hits[0].date == "11/05/2016"
    assert hits[1].title == 'Список школ "ЮКО"'  # HTML entities decoded
    assert hits[1].description == "Информация о школах"
    assert hits[1].url == f"{BASE}/datasets/view?index=mektepter_tizimi"


def test_parse_search_page_empty():
    assert parse_search_page((FIX / "search_empty.html").read_text()) == ([], 0)


def test_parse_versions_sorted_and_deduplicated():
    assert parse_versions((FIX / "view.html").read_text()) == ["v1", "v2", "v9", "v10"]


@respx.mock
async def test_search_sends_language_cookie():
    route = respx.get(f"{BASE}/datasets/search").respond(200, text=(FIX / "search.html").read_text())
    async with EgovClient() as c:
        hits, _ = await c.search("школ", page=2, lang="kk")
    req = route.calls.last.request
    assert req.headers["cookie"] == "egovLang=kk"
    assert parse_qs(urlparse(str(req.url)).query) == {"text": ["школ"], "page": ["2"]}
    assert len(hits) == 2


@respx.mock
async def test_query_encodes_source_as_json():
    route = respx.get(f"{BASE}/api/detailed/ds/v1").respond(200, json={"totalCount": 1, "data": [{"a": "1"}]})
    async with EgovClient() as c:
        res = await c.query("ds", "v1", {"size": 5, "query": {"match": {"x": "Алматы"}}})
    assert res["totalCount"] == 1
    src = parse_qs(urlparse(str(route.calls.last.request.url)).query)["source"][0]
    assert json.loads(src) == {"size": 5, "query": {"match": {"x": "Алматы"}}}


@respx.mock
async def test_query_missing_index_raises_readable_error():
    respx.get(f"{BASE}/api/detailed/nope/v1").respond(
        404, json={"error": "IndexMissingException[[nope] missing]", "status": 404}
    )
    async with EgovClient() as c:
        with pytest.raises(EgovError, match="not found"):
            await c.query("nope", "v1", {})


@respx.mock
async def test_query_bad_query_raises():
    respx.get(f"{BASE}/api/detailed/ds/v1").respond(400, json={"error": "SearchPhaseExecutionException[...]"})
    async with EgovClient() as c:
        with pytest.raises(EgovError, match="rejected"):
            await c.query("ds", "v1", {"query": {"foo": {}}})


@respx.mock
async def test_meta_404():
    respx.get(f"{BASE}/meta/ds/v99").respond(404, text="null")
    async with EgovClient() as c:
        with pytest.raises(EgovError, match="not found"):
            await c.meta("ds", "v99")


@respx.mock
async def test_network_error_wrapped():
    respx.get(f"{BASE}/meta/ds/v1").mock(side_effect=httpx.ConnectError("boom"))
    async with EgovClient() as c:
        with pytest.raises(EgovError, match="Network error"):
            await c.meta("ds", "v1")


@pytest.mark.parametrize("bad", ["../etc", "a/b", "", "x?y=1"])
async def test_rejects_unsafe_names(bad):
    async with EgovClient() as c:
        with pytest.raises(EgovError, match="Invalid"):
            await c.meta(bad, "v1")
