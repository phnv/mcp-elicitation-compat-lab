"""Elicitation probe cases: M1 (E01_code, E01_pure, E04_decline, E04_cancel) (ADR-0001, 0003)."""

from __future__ import annotations

import json
import secrets
from typing import Any

import mcp_types as types
from mcp.server.context import ServerRequestContext
from mcp_types.version import MODERN_PROTOCOL_VERSIONS

from lab.cases import CASES_BY_ID
from lab.records import Action, StagedObservation, new_ulid
from lab.server.app import (
    LabServerState,
    extract_client_info,
    extract_declared_capabilities,
    has_elicitation_capability,
)
from lab.server.state import InvalidStateError, mint_state, verify_state

_M1_ELICITATION_CASES = {"E01_code", "E01_pure", "E04_decline", "E04_cancel"}
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _random_human_code(length: int = 6) -> str:
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(length))


def _build_form(case_id: str, human_code: str | None) -> types.ElicitRequestFormParams:
    """Build non-secret elicitation form params (ADR-0006: never request secrets)."""
    if case_id == "E01_pure":
        return types.ElicitRequestFormParams(
            message="Confirm this test action by checking the box and submitting.",
            requested_schema={
                "type": "object",
                "properties": {
                    "confirm": {
                        "type": "boolean",
                        "title": "Confirm action",
                        "description": "Check to confirm this harmless lab probe.",
                    }
                },
                "required": ["confirm"],
            },
        )

    assert human_code is not None
    if case_id == "E04_decline":
        instruction = (
            f"Lab probe E04_decline (code: {human_code}). "
            "Please click DECLINE on this form to verify decline handling."
        )
    elif case_id == "E04_cancel":
        instruction = (
            f"Lab probe E04_cancel (code: {human_code}). "
            "Please CANCEL / dismiss this form to verify cancel handling."
        )
    else:
        instruction = (
            f"Lab probe {case_id}. Type the confirmation code: {human_code} "
            "and check confirm to prove a person saw this form."
        )

    return types.ElicitRequestFormParams(
        message=instruction,
        requested_schema={
            "type": "object",
            "properties": {
                "confirm": {
                    "type": "boolean",
                    "title": "Confirm action",
                    "description": "Check to confirm.",
                },
                "code": {
                    "type": "string",
                    "title": "Human-presence code",
                    "description": "Enter the short code shown in the message above.",
                },
            },
            "required": ["confirm", "code"],
        },
    )


def _evaluate_elicit_result(
    case_id: str,
    result: types.ElicitResult,
    expected_code: str | None,
) -> tuple[Action, bool | None, bool | None]:
    """Evaluate action, content_valid (missing boolean = 'no'), and code_matched."""
    if result.action == "decline":
        return (Action.DECLINE, None, None)
    if result.action == "cancel":
        return (Action.CANCEL, None, None)
    if result.action != "accept":
        return (Action.ERROR, False, None)

    content = result.content or {}
    # Missing or unticked boolean is strictly treated as "no" (FR-010, ADR-0006)
    confirm_val = content.get("confirm")
    confirmed = confirm_val is True

    if expected_code is None:
        return (Action.ACCEPT, confirmed, None)

    raw_code = content.get("code")
    code_matched = isinstance(raw_code, str) and raw_code.strip().upper() == expected_code.upper()
    content_valid = confirmed and code_matched
    return (Action.ACCEPT, content_valid, code_matched)


def _extract_elicit_response(
    responses: types.InputResponses | None,
    key: str,
) -> types.ElicitResult | None:
    if not responses or key not in responses:
        return None
    raw = responses[key]
    if isinstance(raw, types.ElicitResult):
        return raw
    if isinstance(raw, dict):
        return types.ElicitResult.model_validate(raw)
    return None


async def handle_probe_elicitation(
    ctx: ServerRequestContext[Any, Any],
    params: types.CallToolRequestParams,
    state: LabServerState,
) -> types.CallToolResult | types.InputRequiredResult:
    """Run one elicitation case on 2026-07-28 (MRTR) or 2025-11-25 (legacy)."""
    args = params.arguments or {}
    case_id = str(args.get("case_id", ""))
    client_name, client_version = extract_client_info(ctx)
    declared = extract_declared_capabilities(ctx)

    if case_id not in CASES_BY_ID or CASES_BY_ID[case_id].kind != "elicitation":
        err_msg = f"Unknown elicitation case_id: {case_id!r}"
        state.record_observation(
            StagedObservation(
                run_id=new_ulid(),
                case_id=case_id or "unknown_elicitation",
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

    if case_id not in _M1_ELICITATION_CASES:
        obs = StagedObservation(
            run_id=new_ulid(),
            case_id=case_id,
            client_name=client_name,
            client_version=client_version,
            protocol_version=ctx.protocol_version,
            transport=state.config.transport,
            declared_capabilities=declared,
            request_sent=False,
            action=Action.ERROR,
            elapsed_ms=0,
            error=f"Case {case_id} is scheduled for M2 and not implemented yet",
            rounds=0,
        )
        state.record_observation(obs)
        return types.CallToolResult(
            is_error=True,
            content=[types.TextContent(text=obs.error or "Not implemented")],
        )

    # ADR-0001 / FR-003: never request elicitation if capability is absent
    if not has_elicitation_capability(declared):
        run_id = new_ulid()
        obs = StagedObservation(
            run_id=run_id,
            case_id=case_id,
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
        return types.CallToolResult(
            content=[
                types.TextContent(
                    text=json.dumps(
                        {
                            "run_id": run_id,
                            "case_id": case_id,
                            "status": "not_declared",
                            "message": (
                                "Client did not declare the `elicitation` capability; "
                                "no elicitation request was sent."
                            ),
                        }
                    )
                )
            ]
        )

    is_modern = ctx.protocol_version in MODERN_PROTOCOL_VERSIONS
    if is_modern:
        return await _handle_mrtr_elicitation(ctx, params, state, case_id, declared)
    return await _handle_legacy_elicitation(ctx, state, case_id, declared)


async def _handle_mrtr_elicitation(
    ctx: ServerRequestContext[Any, Any],
    params: types.CallToolRequestParams,
    state: LabServerState,
    case_id: str,
    declared: dict[str, Any],
) -> types.CallToolResult | types.InputRequiredResult:
    client_name, client_version = extract_client_info(ctx)
    clock = state.config.clock

    # Round 1: return input_required with signed requestState
    if params.request_state is None and params.input_responses is None:
        run_id = new_ulid()
        human_code = None if case_id == "E01_pure" else _random_human_code()
        form = _build_form(case_id, human_code)
        token, _nonce = mint_state(
            state.hmac_key,
            case_id=case_id,
            run_id=run_id,
            round_num=1,
            started_mono=clock(),
            extra={"code": human_code},
        )
        return types.InputRequiredResult(
            result_type="input_required",
            input_requests={"elicit": types.ElicitRequest(params=form)},
            request_state=token,
        )

    # Round 2: validate requestState (tamper/case/replay) before any side effect
    if params.request_state is None:
        return types.CallToolResult(
            is_error=True,
            content=[types.TextContent(text="Missing requestState on MRTR retry")],
        )

    try:
        payload = verify_state(
            state.hmac_key,
            params.request_state,
            expected_case_id=case_id,
            consumed_nonces=state.consumed_nonces,
            expected_round=1,
        )
    except InvalidStateError as exc:
        return types.CallToolResult(
            is_error=True,
            content=[types.TextContent(text=f"Rejected invalid requestState: {exc}")],
        )

    # Mark nonce consumed immediately so retries cannot repeat side effects
    state.consumed_nonces.add(str(payload["nonce"]))

    run_id = str(payload["run_id"])
    started_mono = float(payload.get("started_mono", 0.0))
    elapsed_ms = max(0, int((clock() - started_mono) * 1000))
    extra = payload.get("extra") or {}
    expected_code = extra.get("code") if isinstance(extra, dict) else None

    elicit_res = _extract_elicit_response(params.input_responses, "elicit")
    if elicit_res is None:
        obs = StagedObservation(
            run_id=run_id,
            case_id=case_id,
            client_name=client_name,
            client_version=client_version,
            protocol_version=ctx.protocol_version,
            transport=state.config.transport,
            declared_capabilities=declared,
            request_sent=True,
            action=Action.ERROR,
            content_valid=False,
            code_matched=False if expected_code is not None else None,
            elapsed_ms=elapsed_ms,
            error="Missing or invalid 'elicit' entry in inputResponses",
            rounds=1,
        )
        state.record_observation(obs)
        return types.CallToolResult(
            is_error=True,
            content=[types.TextContent(text=obs.error or "Invalid inputResponses")],
        )

    action, content_valid, code_matched = _evaluate_elicit_result(
        case_id, elicit_res, expected_code
    )
    obs = StagedObservation(
        run_id=run_id,
        case_id=case_id,
        client_name=client_name,
        client_version=client_version,
        protocol_version=ctx.protocol_version,
        transport=state.config.transport,
        declared_capabilities=declared,
        request_sent=True,
        action=action,
        content_valid=content_valid,
        code_matched=code_matched,
        elapsed_ms=elapsed_ms,
        error=None,
        rounds=1,
    )
    state.record_observation(obs)

    return types.CallToolResult(
        content=[
            types.TextContent(
                text=json.dumps(
                    {
                        "run_id": run_id,
                        "case_id": case_id,
                        "protocol_version": ctx.protocol_version,
                        "action": action.value,
                        "content_valid": content_valid,
                        "code_matched": code_matched,
                        "elapsed_ms": elapsed_ms,
                        "rounds": 1,
                    }
                )
            )
        ]
    )


async def _handle_legacy_elicitation(
    ctx: ServerRequestContext[Any, Any],
    state: LabServerState,
    case_id: str,
    declared: dict[str, Any],
) -> types.CallToolResult:
    """2025-11-25 compatibility path using server-initiated `elicitation/create`."""
    client_name, client_version = extract_client_info(ctx)
    clock = state.config.clock
    run_id = new_ulid()
    human_code = None if case_id == "E01_pure" else _random_human_code()
    form = _build_form(case_id, human_code)
    started = clock()

    try:
        elicit_res = await ctx.session.elicit_form(
            message=form.message,
            requested_schema=form.requested_schema,
            related_request_id=ctx.request_id,
        )
    except Exception as exc:
        elapsed_ms = max(0, int((clock() - started) * 1000))
        obs = StagedObservation(
            run_id=run_id,
            case_id=case_id,
            client_name=client_name,
            client_version=client_version,
            protocol_version=ctx.protocol_version,
            transport=state.config.transport,
            declared_capabilities=declared,
            request_sent=True,
            action=Action.ERROR,
            content_valid=False,
            code_matched=False if human_code is not None else None,
            elapsed_ms=elapsed_ms,
            error=f"Legacy elicitation/create failed: {exc}",
            rounds=1,
        )
        state.record_observation(obs)
        return types.CallToolResult(
            is_error=True,
            content=[types.TextContent(text=obs.error or "Legacy elicitation error")],
        )

    elapsed_ms = max(0, int((clock() - started) * 1000))
    action, content_valid, code_matched = _evaluate_elicit_result(case_id, elicit_res, human_code)
    obs = StagedObservation(
        run_id=run_id,
        case_id=case_id,
        client_name=client_name,
        client_version=client_version,
        protocol_version=ctx.protocol_version,
        transport=state.config.transport,
        declared_capabilities=declared,
        request_sent=True,
        action=action,
        content_valid=content_valid,
        code_matched=code_matched,
        elapsed_ms=elapsed_ms,
        error=None,
        rounds=1,
    )
    state.record_observation(obs)

    return types.CallToolResult(
        content=[
            types.TextContent(
                text=json.dumps(
                    {
                        "run_id": run_id,
                        "case_id": case_id,
                        "protocol_version": ctx.protocol_version,
                        "action": action.value,
                        "content_valid": content_valid,
                        "code_matched": code_matched,
                        "elapsed_ms": elapsed_ms,
                        "rounds": 1,
                    }
                )
            )
        ]
    )
