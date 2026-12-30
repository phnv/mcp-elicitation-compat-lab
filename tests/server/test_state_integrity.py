"""Tests for requestState integrity and anti-replay (T026, FR-004, FR-005, ADR-0001)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from starlette.testclient import TestClient

from lab.records import read_staged_observations
from lab.server.http import create_http_app
from lab.server.state import InvalidStateError, mint_state, verify_state


def test_hmac_state_helper_rejects_tamper_wrong_case_and_replay() -> None:
    key = b"test-ephemeral-key-32-bytes-long!"
    consumed: set[str] = set()
    token, nonce = mint_state(
        key,
        case_id="E01_code",
        run_id="01TESTRUNID000000000000000",
        round_num=1,
        extra={"code": "AB12"},
    )
    payload = verify_state(
        key,
        token,
        expected_case_id="E01_code",
        consumed_nonces=consumed,
    )
    assert payload["case_id"] == "E01_code"
    assert payload["round"] == 1
    assert payload["extra"] == {"code": "AB12"}

    tampered = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
    with pytest.raises(InvalidStateError):
        verify_state(key, tampered, expected_case_id="E01_code", consumed_nonces=consumed)

    with pytest.raises(InvalidStateError):
        verify_state(key, token, expected_case_id="E04_decline", consumed_nonces=consumed)

    consumed.add(nonce)
    with pytest.raises(InvalidStateError, match="replay"):
        verify_state(key, token, expected_case_id="E01_code", consumed_nonces=consumed)


def _extract_jsonrpc(text: str) -> dict[str, Any]:
    """Extract the JSON-RPC response object from either plain JSON or SSE text."""
    stripped = text.strip()
    if stripped.startswith("{"):
        parsed: dict[str, Any] = json.loads(stripped)
        return parsed
    for line in stripped.splitlines():
        if line.startswith("data:"):
            data_str = line[len("data:") :].strip()
            if data_str:
                parsed = json.loads(data_str)
                return parsed
    raise AssertionError(f"Could not parse JSON-RPC response: {text!r}")


def test_wire_tampered_and_replayed_request_state_rejected(tmp_path: Path) -> None:
    staging = tmp_path / "observations.jsonl"
    app, _state = create_http_app(staging_path=staging)
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
        "MCP-Protocol-Version": "2026-07-28",
        "MCP-Method": "tools/call",
        "MCP-Name": "probe_elicitation",
    }
    modern_meta = {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {"elicitation": {"form": {}}},
        "io.modelcontextprotocol/clientInfo": {"name": "raw-http", "version": "1.0"},
    }

    with TestClient(app, base_url="http://127.0.0.1:8765") as http:
        # Round 1: obtain InputRequiredResult with AES-GCM sealed requestState
        r1 = http.post(
            "/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "_meta": modern_meta,
                    "name": "probe_elicitation",
                    "arguments": {"case_id": "E01_pure"},
                },
            },
        )
        assert r1.status_code == 200
        body1 = _extract_jsonrpc(r1.text)
        result1 = body1["result"]
        assert result1["resultType"] == "input_required"
        sealed_state = result1["requestState"]
        assert isinstance(sealed_state, str) and sealed_state
        req_key = next(iter(result1["inputRequests"].keys()))

        # Tampered wire requestState must be rejected by RequestStateBoundary (-32602)
        r_tamper = http.post(
            "/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "_meta": modern_meta,
                    "name": "probe_elicitation",
                    "arguments": {"case_id": "E01_pure"},
                    "requestState": sealed_state + "tamper",
                    "inputResponses": {req_key: {"action": "accept", "content": {"confirm": True}}},
                },
            },
        )
        body_tamper = _extract_jsonrpc(r_tamper.text)
        assert "error" in body_tamper
        assert body_tamper["error"]["code"] == -32602
        assert len(read_staged_observations(staging)) == 0

        # Valid round 2 completes once and writes 1 observation
        r2 = http.post(
            "/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "_meta": modern_meta,
                    "name": "probe_elicitation",
                    "arguments": {"case_id": "E01_pure"},
                    "requestState": sealed_state,
                    "inputResponses": {req_key: {"action": "accept", "content": {"confirm": True}}},
                },
            },
        )
        assert r2.status_code == 200
        body2 = _extract_jsonrpc(r2.text)
        assert "result" in body2
        assert body2["result"].get("isError") is not True
        assert len(read_staged_observations(staging)) == 1

        # Replaying the exact same sealed requestState must fail and NOT repeat side effects
        r_replay = http.post(
            "/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "_meta": modern_meta,
                    "name": "probe_elicitation",
                    "arguments": {"case_id": "E01_pure"},
                    "requestState": sealed_state,
                    "inputResponses": {req_key: {"action": "accept", "content": {"confirm": True}}},
                },
            },
        )
        body_replay = _extract_jsonrpc(r_replay.text)
        assert body_replay.get("result", {}).get("isError") is True
        assert len(read_staged_observations(staging)) == 1
