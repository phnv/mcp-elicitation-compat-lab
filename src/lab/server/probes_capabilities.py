"""`probe_capabilities` tool implementation (FR-006, ADR-0001, ADR-0006)."""

from __future__ import annotations

import json
from typing import Any

import mcp_types as types
from mcp.server.context import ServerRequestContext

from lab.records import Action, StagedObservation, new_ulid
from lab.server.app import (
    LabServerState,
    extract_client_info,
    extract_declared_capabilities,
)


async def handle_probe_capabilities(
    ctx: ServerRequestContext[Any, Any],
    state: LabServerState,
) -> types.CallToolResult:
    """Record and return protocol version, client info, and raw declared capabilities."""
    client_name, client_version = extract_client_info(ctx)
    declared = extract_declared_capabilities(ctx)
    run_id = new_ulid()

    obs = StagedObservation(
        run_id=run_id,
        case_id="probe_capabilities",
        client_name=client_name,
        client_version=client_version,
        protocol_version=ctx.protocol_version,
        transport=state.config.transport,
        declared_capabilities=declared,
        request_sent=False,
        action=Action.NONE,
        content_valid=None,
        code_matched=None,
        elapsed_ms=0,
        error=None,
        rounds=0,
    )
    state.record_observation(obs)

    payload = {
        "run_id": run_id,
        "protocol_version": ctx.protocol_version,
        "transport": state.config.transport.value,
        "client_name": client_name,
        "client_version": client_version,
        "declared_capabilities": declared,
    }
    return types.CallToolResult(
        content=[types.TextContent(text=json.dumps(payload, indent=2))],
    )
