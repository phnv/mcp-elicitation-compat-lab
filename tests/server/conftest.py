"""In-process SDK client fixtures for deterministic server tests (ADR-0005).

Never launches or drives any IDE or chat application.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import mcp_types as types
import pytest
from mcp import Client
from mcp.client.session import ElicitationFnT
from mcp.server.lowlevel import Server

from lab.records import Transport
from lab.server.app import LabServerConfig, LabServerState, create_lab_server


class FakeClock:
    """Injectable monotonic clock for deterministic elapsed_ms tests."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def fake_clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def staging_path(tmp_path: Path) -> Path:
    return tmp_path / "observations.jsonl"


@pytest.fixture
def lab_server_pair(
    staging_path: Path,
    fake_clock: FakeClock,
) -> tuple[Server[Any], LabServerState]:
    config = LabServerConfig(
        transport=Transport.STDIO,
        staging_path=staging_path,
        clock=fake_clock,
    )
    return create_lab_server(config)


@pytest.fixture
def open_client(
    lab_server_pair: tuple[Server[Any], LabServerState],
) -> Callable[..., Any]:
    """Return an async context manager factory opening an in-process `mcp.Client`.

    Supports selecting protocol version (`mode="2026-07-28"` or `mode="legacy"` for 2025-11-25)
    and declaring or omitting elicitation capabilities.
    """
    server, _state = lab_server_pair

    @asynccontextmanager
    async def _connect(
        *,
        mode: str = "2026-07-28",
        elicitation_callback: ElicitationFnT | None = None,
        elicitation_capabilities: types.ElicitationCapability | None = None,
        client_name: str = "test-inproc-client",
        client_version: str = "1.0.0",
    ) -> AsyncIterator[Client]:
        async with Client(
            server,
            mode=mode,
            elicitation_callback=elicitation_callback,
            elicitation_capabilities=elicitation_capabilities,
            client_info=types.Implementation(name=client_name, version=client_version),
        ) as client:
            yield client

    return _connect
