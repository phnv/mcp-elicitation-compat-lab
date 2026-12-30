"""Tests for F1 model-relayed fallback and submit_answer (T025, ADR-0007)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from confirm_patterns import Method, qualifies_for_write
from lab.cases import get_case
from lab.records import Action, Verdict, read_staged_observations
from lab.verdict import derive_verdict


@pytest.mark.parametrize("mode", ["2026-07-28", "legacy"])
async def test_f1_round_trip_and_never_qualifies(
    open_client: Callable[..., Any],
    staging_path: Path,
    mode: str,
) -> None:
    async with open_client(mode=mode, elicitation_callback=None) as client:
        first = await client.call_tool("probe_fallback", {"pattern_id": "F1"})
        assert not first.is_error
        payload = json.loads(first.content[0].text)
        run_id = payload["run_id"]
        assert run_id
        assert "question" in payload

        second = await client.call_tool(
            "submit_answer",
            {"run_id": run_id, "answer": "yes, save to notes/demo.md"},
        )
        assert not second.is_error
        second_payload = json.loads(second.content[0].text)
        assert second_payload["run_id"] == run_id
        assert second_payload["qualifies_as_confirmation"] is False

        # Re-submitting the same run_id is idempotent (no duplicate observation)
        dup = await client.call_tool(
            "submit_answer",
            {"run_id": run_id, "answer": "yes, save to notes/demo.md"},
        )
        assert not dup.is_error

    observations = read_staged_observations(staging_path)
    f1_obs = [o for o in observations if o.case_id == "F1"]
    assert len(f1_obs) == 1
    obs = f1_obs[0]
    assert obs.run_id == run_id
    assert obs.request_sent is False
    assert obs.action is Action.ACCEPT
    assert obs.content_valid is True
    assert derive_verdict(get_case("F1"), obs, ui_rendered=True) is Verdict.WORKS
    assert qualifies_for_write(Method.MODEL_RELAY, client_forces_approval=True) is False
    assert get_case("F1").counts_as_confirmation is False
