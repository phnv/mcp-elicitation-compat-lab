"""Low-level official MCP SDK server wiring (ADR-0001, ADR-0003, ADR-0004)."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import mcp_types as types
from mcp.server.context import ServerRequestContext
from mcp.server.lowlevel import Server
from mcp.server.request_state import RequestStateBoundary, RequestStateSecurity

from lab.records import (
    DEFAULT_STAGING_PATH,
    Action,
    StagedObservation,
    Transport,
    append_staged_observation,
    new_ulid,
)

SERVER_NAME = "mcp-elicitation-compat-lab"
SERVER_VERSION = "0.1.0"


@dataclass
class LabServerConfig:
    """Configuration for a probe server instance."""

    transport: Transport = Transport.STDIO
    staging_path: Path = DEFAULT_STAGING_PATH
    remote: bool = False
    clock: Callable[[], float] = time.monotonic


@dataclass
class LabServerState:
    """Per-server-process runtime state (ephemeral, no database; ADR-0004)."""

    config: LabServerConfig = field(default_factory=LabServerConfig)
    # Populated by US1/US5 probe modules (F1 pending runs, anti-replay, etc.)
    pending_f1: dict[str, dict[str, Any]] = field(default_factory=dict)
    completed_f1: dict[str, str] = field(default_factory=dict)
    consumed_nonces: set[str] = field(default_factory=set)
    hmac_key: bytes = field(default_factory=lambda: _random_key())

    def record_observation(self, obs: StagedObservation) -> StagedObservation:
        return append_staged_observation(obs, path=self.config.staging_path)


def _random_key() -> bytes:
    import secrets

    return secrets.token_bytes(32)


def extract_client_info(ctx: ServerRequestContext[Any, Any]) -> tuple[str, str | None]:
    """Return `(client_name, client_version)` from request envelope or initialize params."""
    params = ctx.session.client_params
    if params is not None and params.client_info is not None:
        return (params.client_info.name or "unknown", params.client_info.version)
    return ("unknown", None)


def extract_declared_capabilities(ctx: ServerRequestContext[Any, Any]) -> dict[str, Any]:
    """Return raw declared client capabilities as a JSON-safe dict (excluding unset fields)."""
    caps = ctx.session.client_capabilities
    if caps is None:
        return {}
    dumped: dict[str, Any] = caps.model_dump(mode="json", by_alias=True, exclude_none=True)
    return dumped


def has_elicitation_capability(declared: dict[str, Any]) -> bool:
    """True when the client declared the `elicitation` capability."""
    return "elicitation" in declared and declared["elicitation"] is not None


def _tool_definitions() -> list[types.Tool]:
    """Tool registry matching contracts/mcp-tools.md."""
    return [
        types.Tool(
            name="probe_capabilities",
            description=(
                "Log and return protocol version, client name/version, and raw declared "
                "capabilities."
            ),
            input_schema={
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="probe_elicitation",
            description="Run one elicitation compatibility probe case (E01-E08).",
            input_schema={
                "type": "object",
                "properties": {
                    "case_id": {
                        "type": "string",
                        "description": (
                            "Sub-case ID: E01_code, E01_pure, E02, E03, E04_decline, "
                            "E04_cancel, E05_10s, E05_80s, E05_100s, E05_240s, E06, E07, E08"
                        ),
                    }
                },
                "required": ["case_id"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="probe_model_request",
            description="Run one MRTR model-completion probe case (C01). Never confirmation.",
            input_schema={
                "type": "object",
                "properties": {
                    "case_id": {
                        "type": "string",
                        "enum": ["C01"],
                    }
                },
                "required": ["case_id"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="probe_fallback",
            description="Run one fallback confirmation pattern probe (F1-F5).",
            input_schema={
                "type": "object",
                "properties": {
                    "pattern_id": {
                        "type": "string",
                        "enum": ["F1", "F2", "F3", "F4", "F5"],
                    }
                },
                "required": ["pattern_id"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="submit_answer",
            description=(
                "Complete a model-relayed fallback round (F1). Never counts as confirmation."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "run_id": {"type": "string"},
                    "answer": {"type": "string"},
                },
                "required": ["run_id", "answer"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="commit",
            description="Complete a preview-then-commit (F2/F4) or link (F3) round. Idempotent.",
            input_schema={
                "type": "object",
                "properties": {
                    "token": {"type": "string"},
                },
                "required": ["token"],
                "additionalProperties": False,
            },
            annotations=types.ToolAnnotations(destructive_hint=True),
        ),
    ]


def create_lab_server(config: LabServerConfig | None = None) -> tuple[Server[Any], LabServerState]:
    """Build a low-level MCP `Server` wired with tool handlers and `RequestStateBoundary`."""
    state = LabServerState(config=config or LabServerConfig())

    async def handle_list_tools(
        ctx: ServerRequestContext[Any, Any],
        params: types.PaginatedRequestParams | None,
    ) -> types.ListToolsResult:
        _ = ctx, params
        return types.ListToolsResult(tools=_tool_definitions())

    async def handle_call_tool(
        ctx: ServerRequestContext[Any, Any],
        params: types.CallToolRequestParams,
    ) -> types.CallToolResult | types.InputRequiredResult:
        name = params.name
        args = params.arguments or {}

        if name == "probe_capabilities":
            from lab.server.probes_capabilities import handle_probe_capabilities

            return await handle_probe_capabilities(ctx, state)

        if name == "probe_elicitation":
            from lab.server.probes_elicitation import handle_probe_elicitation

            return await handle_probe_elicitation(ctx, params, state)

        if name == "probe_fallback":
            from lab.server.probes_fallback import handle_probe_fallback

            return await handle_probe_fallback(ctx, args, state)

        if name == "submit_answer":
            from lab.server.probes_fallback import handle_submit_answer

            return await handle_submit_answer(ctx, args, state)

        if name in ("probe_model_request", "commit"):
            client_name, client_version = extract_client_info(ctx)
            obs = StagedObservation(
                run_id=new_ulid(),
                case_id=str(args.get("case_id") or name),
                client_name=client_name,
                client_version=client_version,
                protocol_version=ctx.protocol_version,
                transport=state.config.transport,
                declared_capabilities=extract_declared_capabilities(ctx),
                request_sent=False,
                action=Action.ERROR,
                elapsed_ms=0,
                error=f"{name} is scheduled for M2 and not implemented yet",
                rounds=0,
            )
            state.record_observation(obs)
            return types.CallToolResult(
                is_error=True,
                content=[types.TextContent(text=obs.error or "Not implemented")],
            )

        client_name, client_version = extract_client_info(ctx)
        err_msg = f"Unknown tool: {name}"
        state.record_observation(
            StagedObservation(
                run_id=new_ulid(),
                case_id=name or "unknown_tool",
                client_name=client_name,
                client_version=client_version,
                protocol_version=ctx.protocol_version,
                transport=state.config.transport,
                declared_capabilities=extract_declared_capabilities(ctx),
                request_sent=False,
                action=Action.ERROR,
                elapsed_ms=0,
                error=err_msg,
                rounds=0,
            )
        )
        return types.CallToolResult(
            is_error=True,
            content=[types.TextContent(text=err_msg)],
        )

    server: Server[Any] = Server(
        SERVER_NAME,
        version=SERVER_VERSION,
        instructions=(
            "MCP Elicitation Compatibility Lab probe server. Deterministic; makes no file "
            "writes and no LLM calls."
        ),
        on_list_tools=handle_list_tools,
        on_call_tool=handle_call_tool,
    )
    server.middleware.append(
        RequestStateBoundary(
            RequestStateSecurity.ephemeral(ttl=600.0),
            default_audience=SERVER_NAME,
        )
    )
    return server, state
