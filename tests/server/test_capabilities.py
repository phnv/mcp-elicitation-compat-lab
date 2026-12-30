"""Tests for probe_capabilities (T021, FR-006)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import mcp_types as types
import pytest
from mcp.client.context import ClientRequestContext

from lab.records import read_staged_observations


async def _dummy_elicit(
    context: ClientRequestContext,
    params: types.ElicitRequestParams,
) -> types.ElicitResult:
    _ = context, params
    return types.ElicitResult(action="decline")


@pytest.mark.parametrize(
    ("mode", "expected_proto"),
    [("2026-07-28", "2026-07-28"), ("legacy", "2025-11-25")],
)
async def test_probe_capabilities_records_protocol_client_and_raw_caps(
    open_client: Callable[..., Any],
    staging_path: Path,
    mode: str,
    expected_proto: str,
) -> None:
    async with open_client(
        mode=mode,
        elicitation_callback=_dummy_elicit,
        elicitation_capabilities=types.ElicitationCapability(
            form=types.FormElicitationCapability()
        ),
        client_name="inspector-sim",
        client_version="2.3.4",
    ) as client:
        result = await client.call_tool("probe_capabilities", {})

    assert not result.is_error
    text = result.content[0].text
    payload = json.loads(text)
    assert payload["protocol_version"] == expected_proto
    assert payload["client_name"] == "inspector-sim"
    assert payload["client_version"] == "2.3.4"
    assert "elicitation" in payload["declared_capabilities"]

    observations = read_staged_observations(staging_path)
    assert len(observations) == 1
    obs = observations[0]
    assert obs.case_id == "probe_capabilities"
    assert obs.protocol_version == expected_proto
    assert obs.client_name == "inspector-sim"
    assert obs.client_version == "2.3.4"
    assert "elicitation" in obs.declared_capabilities
    assert obs.request_sent is False
