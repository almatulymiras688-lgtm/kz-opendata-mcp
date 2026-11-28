"""The streamable HTTP mode used for remote hosting."""

from starlette.testclient import TestClient

from kz_opendata_mcp import __version__, server

HEADERS = {"accept": "application/json, text/event-stream", "mcp-protocol-version": "2025-06-18"}


def _app():
    return server.mcp.streamable_http_app(stateless_http=True, json_response=True, host="0.0.0.0")


def test_health_and_tools_over_http():
    with TestClient(_app()) as client:
        health = client.get("/health")
        assert health.json() == {"status": "ok", "server": "kz-opendata", "version": __version__}

        init = client.post(
            "/mcp",
            headers=HEADERS,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "1"},
                },
            },
        )
        assert init.status_code == 200
        assert init.json()["result"]["serverInfo"]["name"] == "kz-opendata"

        tools = client.post("/mcp", headers=HEADERS, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = {t["name"] for t in tools.json()["result"]["tools"]}
        assert names == {"search_datasets", "get_dataset_info", "query_dataset", "aggregate_dataset"}


def test_main_picks_http_transport(monkeypatch):
    calls = []
    monkeypatch.setattr(server.mcp, "run", lambda *a, **kw: calls.append((a, kw)))
    server.main(["--transport", "http", "--host", "0.0.0.0", "--port", "9000"])
    assert calls == [
        (
            ("streamable-http",),
            {"host": "0.0.0.0", "port": 9000, "stateless_http": True, "json_response": True},
        )
    ]
    calls.clear()
    monkeypatch.setenv("MCP_TRANSPORT", "stdio")
    server.main([])
    assert calls == [((), {})]
