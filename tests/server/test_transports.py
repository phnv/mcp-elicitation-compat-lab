"""Tests for stdio and Streamable HTTP transports + fast server/discover (T027, ADR-0003)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import mcp_types as types
import pytest
from mcp import Client, StdioServerParameters
from starlette.testclient import TestClient

from lab.records import Transport, read_staged_observations
from lab.server.http import create_http_app


@pytest.mark.parametrize(
    ("mode", "expected_proto"),
    [("auto", "2026-07-28"), ("legacy", "2025-11-25")],
)
async def test_stdio_transport_lists_tools_and_probes_capabilities(
    tmp_path: Path,
    mode: str,
    expected_proto: str,
) -> None:
    staging = tmp_path / "stdio_obs.jsonl"
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "lab.cli", "serve", "--transport", "stdio", "--staging", str(staging)],
    )
    async with Client(
        params,
        mode=mode,
        client_info=types.Implementation(name="stdio-test", version="0.1"),
    ) as client:
        tools = await client.list_tools()
        names = {t.name for t in tools.tools}
        assert {"probe_capabilities", "probe_elicitation", "probe_fallback", "submit_answer"} <= (
            names
        )
        res = await client.call_tool("probe_capabilities", {})
        payload = json.loads(res.content[0].text)
        assert payload["protocol_version"] == expected_proto
        assert payload["client_name"] == "stdio-test"


def test_http_transport_answers_discover_fast_and_health(tmp_path: Path) -> None:
    app, _state = create_http_app(staging_path=tmp_path / "http_obs.jsonl")
    with TestClient(app, base_url="http://127.0.0.1:8765") as http:
        health = http.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        started = time.monotonic()
        resp = http.post(
            "/mcp",
            headers={
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                "MCP-Protocol-Version": "2026-07-28",
                "MCP-Method": "server/discover",
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "server/discover",
                "params": {
                    "_meta": {
                        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                        "io.modelcontextprotocol/clientCapabilities": {},
                    }
                },
            },
        )
        elapsed = time.monotonic() - started
        assert elapsed < 5.0
        assert resp.status_code == 200
        body = resp.text
        assert "2026-07-28" in body


def _parse_rpc_payload(text: str) -> dict[str, object]:
    stripped = text.strip()
    if stripped.startswith("{"):
        parsed: dict[str, object] = json.loads(stripped)
        return parsed
    for line in stripped.splitlines():
        if line.startswith("data:"):
            data_part = line[len("data:") :].strip()
            if data_part:
                parsed = json.loads(data_part)
                return parsed
    raise AssertionError(f"Unparseable HTTP MCP body: {text!r}")


def test_http_cors_preflight_and_dual_protocol_tool_calls(tmp_path: Path) -> None:
    staging = tmp_path / "http_dual_obs.jsonl"
    app, _state = create_http_app(staging_path=staging)

    with TestClient(app, base_url="http://127.0.0.1:8765") as http:
        # 1. CORS preflight for browser-based MCP Inspector direct mode
        preflight = http.options(
            "/mcp",
            headers={
                "Origin": "http://localhost:6274",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type, mcp-protocol-version",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers.get("access-control-allow-origin") == "http://localhost:6274"

        # 2. Modern 2026-07-28 tool call over Streamable HTTP
        r26 = http.post(
            "/mcp",
            headers={
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                "MCP-Protocol-Version": "2026-07-28",
                "MCP-Method": "tools/call",
                "MCP-Name": "probe_capabilities",
            },
            json={
                "jsonrpc": "2.0",
                "id": 10,
                "method": "tools/call",
                "params": {
                    "_meta": {
                        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                        "io.modelcontextprotocol/clientCapabilities": {},
                        "io.modelcontextprotocol/clientInfo": {
                            "name": "http-modern-client",
                            "version": "1.0",
                        },
                    },
                    "name": "probe_capabilities",
                    "arguments": {},
                },
            },
        )
        assert r26.status_code == 200
        body26 = _parse_rpc_payload(r26.text)
        assert "result" in body26

        # 3. Legacy 2025-11-25 initialize -> initialized -> tools/call over Streamable HTTP
        init = http.post(
            "/mcp",
            headers={
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-11-25",
                    "capabilities": {},
                    "clientInfo": {"name": "http-legacy-client", "version": "0.9"},
                },
            },
        )
        assert init.status_code == 200
        session_id = init.headers.get("mcp-session-id")
        assert session_id

        notif = http.post(
            "/mcp",
            headers={
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                "Mcp-Session-Id": session_id,
                "MCP-Protocol-Version": "2025-11-25",
            },
            json={"jsonrpc": "2.0", "method": "notifications/initialized"},
        )
        assert notif.status_code in (200, 202)

        r25 = http.post(
            "/mcp",
            headers={
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                "Mcp-Session-Id": session_id,
                "MCP-Protocol-Version": "2025-11-25",
            },
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "probe_capabilities", "arguments": {}},
            },
        )
        assert r25.status_code == 200
        body25 = _parse_rpc_payload(r25.text)
        assert "result" in body25

    obs_list = read_staged_observations(staging)
    assert len(obs_list) == 2
    assert {o.transport for o in obs_list} == {Transport.HTTP}
    assert {o.protocol_version for o in obs_list} == {"2026-07-28", "2025-11-25"}
