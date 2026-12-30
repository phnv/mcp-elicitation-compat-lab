"""Tests for E04_decline and E04_cancel on both protocol versions (T024, ADR-0001, ADR-0011)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

import mcp_types as types
import pytest
from mcp.client.context import ClientRequestContext

from lab.cases import get_case
from lab.records import Action, Verdict, read_staged_observations
from lab.verdict import derive_verdict


@pytest.mark.parametrize("mode", ["2026-07-28", "legacy"])
@pytest.mark.parametrize(
    ("case_id", "reply_action", "expected_action"),
    [
        ("E04_decline", "decline", Action.DECLINE),
        ("E04_cancel", "cancel", Action.CANCEL),
    ],
)
async def test_e04_decline_and_cancel_count_as_works(
    open_client: Callable[..., Any],
    staging_path: Path,
    mode: str,
    case_id: str,
    reply_action: Literal["decline", "cancel"],
    expected_action: Action,
) -> None:
    async def on_elicit(
        context: ClientRequestContext,
        params: types.ElicitRequestParams,
    ) -> types.ElicitResult:
        _ = context, params
        return types.ElicitResult(action=reply_action)

    async with open_client(mode=mode, elicitation_callback=on_elicit) as client:
        result = await client.call_tool("probe_elicitation", {"case_id": case_id})

    assert not result.is_error
    obs = read_staged_observations(staging_path)[-1]
    assert obs.case_id == case_id
    assert obs.request_sent is True
    assert obs.action is expected_action
    assert derive_verdict(get_case(case_id), obs, ui_rendered=True) is Verdict.WORKS
