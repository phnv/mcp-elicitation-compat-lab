"""Fallback pattern probes: M1 implements F1 and `submit_answer` (ADR-0007, ADR-0012)."""

from __future__ import annotations

import json
from typing import Any

import mcp_types as types
from mcp.server.context import ServerRequestContext

from confirm_patterns import Method, qualifies_for_write
from lab.records import Action, StagedObservation, new_ulid
from lab.server.app import (
    LabServerState,
    extract_client_info,
    extract_declared_capabilities,
)


async def handle_probe_fallback(
    ctx: ServerRequestContext[Any, Any],
    args: dict[str, Any],
    state: LabServerState,
) -> types.CallToolResult:
    """Start a fallback probe. M1 implements F1; F2-F5 arrive in M2."""
    pattern_id = str(args.get("pattern_id", ""))
    client_name, client_version = extract_client_info(ctx)
    declared = extract_declared_capabilities(ctx)

    if pattern_id != "F1":
        if pattern_id in ("F2", "F3", "F4", "F5"):
            msg = f"Fallback pattern {pattern_id} is scheduled for M2 and not implemented yet"
        else:
            msg = f"Unknown fallback pattern_id: {pattern_id!r}"
        obs = StagedObservation(
            run_id=new_ulid(),
            case_id=pattern_id or "unknown_fallback",
            client_name=client_name,
            client_version=client_version,
            protocol_version=ctx.protocol_version,
            transport=state.config.transport,
            declared_capabilities=declared,
            request_sent=False,
            action=Action.ERROR,
            elapsed_ms=0,
            error=msg,
            rounds=0,
        )
        state.record_observation(obs)
        return types.CallToolResult(is_error=True, content=[types.TextContent(text=msg)])

    run_id = new_ulid()
    question = (
        "Lab probe F1 (model-relayed fallback): Please ask the user whether to save the "
        "sample note to `notes/probe-demo.md`, wait for their answer, and then call "
        f"`submit_answer` with run_id={run_id!r} and their answer."
    )
    state.pending_f1[run_id] = {
        "started_mono": state.config.clock(),
        "client_name": client_name,
        "client_version": client_version,
        "protocol_version": ctx.protocol_version,
        "declared_capabilities": declared,
    }
    payload = {
        "run_id": run_id,
        "pattern_id": "F1",
        "question": question,
        "next_tool": "submit_answer",
        "qualifies_as_confirmation": qualifies_for_write(Method.MODEL_RELAY),
    }
    return types.CallToolResult(content=[types.TextContent(text=json.dumps(payload, indent=2))])


async def handle_submit_answer(
    ctx: ServerRequestContext[Any, Any],
    args: dict[str, Any],
    state: LabServerState,
) -> types.CallToolResult:
    """Complete an F1 round idempotently. Never counts as human confirmation (ADR-0007)."""
    run_id = str(args.get("run_id", "")).strip()
    answer = str(args.get("answer", "")).strip()
    client_name, client_version = extract_client_info(ctx)
    declared = extract_declared_capabilities(ctx)

    if not run_id:
        err_msg = "run_id is required"
        state.record_observation(
            StagedObservation(
                run_id=new_ulid(),
                case_id="F1",
                client_name=client_name,
                client_version=client_version,
                protocol_version=ctx.protocol_version,
                transport=state.config.transport,
                declared_capabilities=declared,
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

    # Idempotent retry for already-completed F1 run_id (ADR-0001)
    if run_id in state.completed_f1:
        return types.CallToolResult(
            content=[
                types.TextContent(
                    text=json.dumps(
                        {
                            "run_id": run_id,
                            "case_id": "F1",
                            "status": "already_submitted",
                            "qualifies_as_confirmation": False,
                        }
                    )
                )
            ]
        )

    pending = state.pending_f1.pop(run_id, None)
    if pending is None:
        err_msg = f"Unknown or expired F1 run_id: {run_id!r}"
        state.record_observation(
            StagedObservation(
                run_id=new_ulid(),
                case_id="F1",
                client_name=client_name,
                client_version=client_version,
                protocol_version=ctx.protocol_version,
                transport=state.config.transport,
                declared_capabilities=declared,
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

    elapsed_ms = max(0, int((state.config.clock() - float(pending["started_mono"])) * 1000))
    content_valid = bool(answer)
    state.completed_f1[run_id] = answer

    obs = StagedObservation(
        run_id=run_id,
        case_id="F1",
        client_name=client_name,
        client_version=client_version,
        protocol_version=ctx.protocol_version,
        transport=state.config.transport,
        declared_capabilities=declared,
        request_sent=False,
        action=Action.ACCEPT if content_valid else Action.ERROR,
        content_valid=content_valid,
        code_matched=None,
        elapsed_ms=elapsed_ms,
        error=None if content_valid else "Empty answer supplied to submit_answer",
        rounds=1,
    )
    state.record_observation(obs)

    payload = {
        "run_id": run_id,
        "case_id": "F1",
        "status": "recorded",
        "content_valid": content_valid,
        "qualifies_as_confirmation": qualifies_for_write(Method.MODEL_RELAY),
        "note": "Model-relayed answers (F1) never qualify as human confirmation for file writes.",
    }
    return types.CallToolResult(content=[types.TextContent(text=json.dumps(payload, indent=2))])
