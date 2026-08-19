"""Gateway credential middleware tests: missing-header 401, and header
values correctly reaching the per-request contextvar (no global-state
leakage across requests).

This server requires 5 headers (not 1) — X-Oitvoip-Site,
X-Oitvoip-Client-Id, X-Oitvoip-Client-Secret, X-Oitvoip-Username, and
X-Oitvoip-Password — matching MSPbots' own stored credential fields for
this integration (OAuth2 password grant against a NetSapiens PBX).
"""

from starlette.testclient import TestClient

from oitvoip_mcp.__main__ import _build_http_app
from oitvoip_mcp.config import Settings
from oitvoip_mcp.server import create_mcp_server, get_client_from_context

REQUIRED_HEADERS = [
    "X-Oitvoip-Site",
    "X-Oitvoip-Client-Id",
    "X-Oitvoip-Client-Secret",
    "X-Oitvoip-Username",
    "X-Oitvoip-Password",
]


def _make_app():
    settings = Settings()
    mcp = create_mcp_server(settings)
    return _build_http_app(mcp, settings), settings


def test_health_is_local_and_does_not_require_credentials():
    app, _ = _make_app()
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


def test_missing_all_headers_returns_401_with_required_headers_listed():
    app, _ = _make_app()
    with TestClient(app) as client:
        resp = client.post(
            "/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            headers={"Accept": "application/json, text/event-stream"},
        )
        assert resp.status_code == 401
        body = resp.json()
        assert body["required_headers"] == REQUIRED_HEADERS


def test_missing_one_of_five_headers_still_returns_401():
    # Only 4 of the 5 required headers present — confirms all five are
    # independently enforced, not just "at least one of them".
    app, _ = _make_app()
    with TestClient(app) as client:
        resp = client.post(
            "/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            headers={
                "Accept": "application/json, text/event-stream",
                "X-Oitvoip-Site": "pbx.example.com",
                "X-Oitvoip-Client-Id": "58900.mspbot",
                "X-Oitvoip-Client-Secret": "secret",
                "X-Oitvoip-Username": "1000@example",
                # X-Oitvoip-Password intentionally omitted
            },
        )
        assert resp.status_code == 401
        body = resp.json()
        assert "X-Oitvoip-Password" in body["required_headers"]


def test_all_headers_present_reaches_request_context():
    # Directly exercises the middleware's contextvar plumbing without a full
    # MCP protocol round-trip: confirms the header values that arrive on the
    # request are exactly what get_client_from_context sees, and that they
    # are reset afterward (no leakage to the next request).
    import asyncio

    from oitvoip_mcp.server import GatewayTokenMiddleware, _gateway_creds_var

    settings = Settings()
    seen = {}

    async def fake_app(scope, receive, send):
        seen["creds"] = _gateway_creds_var.get()
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    middleware = GatewayTokenMiddleware(fake_app, settings)

    async def run():
        scope = {
            "type": "http",
            "path": "/mcp",
            "headers": [
                (b"x-oitvoip-site", b"pbx.example.com"),
                (b"x-oitvoip-client-id", b"58900.mspbot"),
                (b"x-oitvoip-client-secret", b"test-secret"),
                (b"x-oitvoip-username", b"1000@example"),
                (b"x-oitvoip-password", b"test-password"),
            ],
        }

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        sent = []

        async def send(message):
            sent.append(message)

        await middleware(scope, receive, send)

    asyncio.run(run())
    assert seen["creds"] == (
        "pbx.example.com",
        "58900.mspbot",
        "test-secret",
        "1000@example",
        "test-password",
    )
    # After the request completes, the contextvar must be reset — a fresh
    # get() outside any request context sees no leftover credential.
    assert _gateway_creds_var.get() is None


def test_client_factory_returns_none_without_context():
    settings = Settings()
    assert get_client_from_context(settings) is None
