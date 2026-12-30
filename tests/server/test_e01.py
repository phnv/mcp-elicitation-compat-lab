"""Tests for E01_code and E01_pure on 2026-07-28 (MRTR) and 2025-11-25 (legacy) (T023)."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import mcp_types as types
import pytest
from mcp.client.context import ClientRequestContext

from lab.cases import get_case
from lab.records import Action, Verdict, read_staged_observations
from lab.verdict import derive_verdict

CODE_RE = re.compile(r"code:\s*([A-Z0-9]{4,8})")


@pytest.mark.parametrize(
    ("mode", "expected_proto"),
    [("2026-07-28", "2026-07-28"), ("legacy", "2025-11-25")],
)
async def test_e01_code_round_trip_accept(
    open_client: Callable[..., Any],
    staging_path: Path,
    mode: str,
    expected_proto: str,
) -> None:
    seen_messages: list[str] = []

    async def on_elicit(
        context: ClientRequestContext,
        params: types.ElicitRequestParams,
    ) -> types.ElicitResult:
        _ = context
        assert isinstance(params, types.ElicitRequestFormParams)
        seen_messages.append(params.message)
        match = CODE_RE.search(params.message)
        assert match is not None, f"No human-presence code in message: {params.message}"
        return types.ElicitResult(
            action="accept",
            content={"confirm": True, "code": match.group(1)},
        )

    async with open_client(mode=mode, elicitation_callback=on_elicit) as client:
        result = await client.call_tool("probe_elicitation", {"case_id": "E01_code"})

    assert not result.is_error
    assert len(seen_messages) == 1
    observations = read_staged_observations(staging_path)
    assert len(observations) == 1
    obs = observations[0]
    assert obs.case_id == "E01_code"
    assert obs.protocol_version == expected_proto
    assert obs.request_sent is True
    assert obs.action is Action.ACCEPT
    assert obs.content_valid is True
    assert obs.code_matched is True
    assert obs.rounds == 1
    assert derive_verdict(get_case("E01_code"), obs, ui_rendered=True) is Verdict.WORKS


@pytest.mark.parametrize("mode", ["2026-07-28", "legacy"])
async def test_e01_code_mismatch_and_missing_boolean_treated_as_no(
    open_client: Callable[..., Any],
    staging_path: Path,
    mode: str,
) -> None:
    async def wrong_code(
        context: ClientRequestContext,
        params: types.ElicitRequestParams,
    ) -> types.ElicitResult:
        _ = context, params
        # Missing boolean `confirm` -> treated as "no"; wrong code -> code_matched False
        return types.ElicitResult(action="accept", content={"code": "WRONG"})

    async with open_client(mode=mode, elicitation_callback=wrong_code) as client:
        await client.call_tool("probe_elicitation", {"case_id": "E01_code"})

    obs = read_staged_observations(staging_path)[-1]
    assert obs.action is Action.ACCEPT
    assert obs.code_matched is False
    assert obs.content_valid is False
    assert (
        derive_verdict(get_case("E01_code"), obs, ui_rendered=True) is Verdict.DECLARED_BUT_BROKEN
    )


@pytest.mark.parametrize(
    ("mode", "expected_proto"),
    [("2026-07-28", "2026-07-28"), ("legacy", "2025-11-25")],
)
async def test_e01_pure_has_no_code_field(
    open_client: Callable[..., Any],
    staging_path: Path,
    mode: str,
    expected_proto: str,
) -> None:
    async def on_elicit(
        context: ClientRequestContext,
        params: types.ElicitRequestParams,
    ) -> types.ElicitResult:
        _ = context
        assert isinstance(params, types.ElicitRequestFormParams)
        props = params.requested_schema.get("properties", {})
        assert "code" not in props
        assert "confirm" in props
        return types.ElicitResult(action="accept", content={"confirm": True})

    async with open_client(mode=mode, elicitation_callback=on_elicit) as client:
        result = await client.call_tool("probe_elicitation", {"case_id": "E01_pure"})

    assert not result.is_error
    obs = read_staged_observations(staging_path)[-1]
    assert obs.case_id == "E01_pure"
    assert obs.protocol_version == expected_proto
    assert obs.action is Action.ACCEPT
    assert obs.content_valid is True
    assert obs.code_matched is None
    assert derive_verdict(get_case("E01_pure"), obs, ui_rendered=True) is Verdict.WORKS
