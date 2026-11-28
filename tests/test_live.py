"""Smoke tests against the real portal. Run with: pytest -m live"""

import pytest

from kz_opendata_mcp import server
from kz_opendata_mcp.client import EgovClient
from kz_opendata_mcp.server import mcp

pytestmark = pytest.mark.live


@pytest.fixture(autouse=True)
async def real_client():
    server.set_client(EgovClient())
    yield
    await server.get_client().aclose()
    server.set_client(None)


async def _call(name, **args):
    return (await mcp.call_tool(name, args)).structured_content


async def test_live_end_to_end():
    found = await _call("search_datasets", query="школ")
    assert found["datasets"], "search returned nothing"

    info = await _call("get_dataset_info", dataset="mektepter_tizimi", version="v1")
    assert info["row_count"] > 0 and info["fields"]

    rows = await _call(
        "query_dataset", dataset="mektepter_tizimi", version="v1", filters={"name": "Арыс"}, limit=3
    )
    assert rows["total_matches"] > 0 and len(rows["rows"]) == 3

    agg = await _call("aggregate_dataset", dataset="mektepter_tizimi", version="v1", group_by="name")
    assert agg["groups"] and agg["rows_scanned"] == agg["rows_matched"]
