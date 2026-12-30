"""Tests for missing elicitation capability -> not_declared, under 5s (T022, FR-003, SC-006)."""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from lab.cases import get_case
from lab.records import Action, Verdict, read_staged_observations
from lab.verdict import derive_verdict


@pytest.mark.parametrize("mode", ["2026-07-28", "legacy"])
async def test_no_elicitation_capability_returns_plain_result_fast(
    open_client: Callable[..., Any],
    staging_path: Path,
    mode: str,
) -> None:
    started = time.monotonic()
    async with open_client(mode=mode, elicitation_callback=None) as client:
        result = await client.call_tool("probe_elicitation", {"case_id": "E01_code"})
    elapsed = time.monotonic() - started

    assert elapsed < 5.0
    assert not result.is_error
    body = result.content[0].text
    assert "not_declared" in body.lower() or "not declared" in body.lower()

    observations = read_staged_observations(staging_path)
    assert len(observations) == 1
    obs = observations[0]
    assert obs.case_id == "E01_code"
    assert obs.request_sent is False
    assert obs.action is Action.NONE
    assert "elicitation" not in obs.declared_capabilities
    assert derive_verdict(get_case("E01_code"), obs, ui_rendered=False) is Verdict.NOT_DECLARED
