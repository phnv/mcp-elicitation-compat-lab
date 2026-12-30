"""Tests that invalid/unknown tool calls append failure observations (T106, contracts/mcp-tools)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from lab.records import Action, read_staged_observations


async def test_invalid_calls_append_error_observations(
    open_client: Callable[..., Any],
    staging_path: Path,
) -> None:
    async with open_client(mode="2026-07-28", elicitation_callback=None) as client:
        r1 = await client.call_tool("nonexistent_tool", {})
        assert r1.is_error

        r2 = await client.call_tool("probe_elicitation", {"case_id": "E99_unknown"})
        assert r2.is_error

        r3 = await client.call_tool("submit_answer", {"run_id": "", "answer": "yes"})
        assert r3.is_error

        r4 = await client.call_tool("submit_answer", {"run_id": "UNKNOWN_ID", "answer": "yes"})
        assert r4.is_error

    obs_list = read_staged_observations(staging_path)
    assert len(obs_list) == 4
    assert all(o.action is Action.ERROR for o in obs_list)
    assert all(o.request_sent is False for o in obs_list)
    assert all(o.error for o in obs_list)

