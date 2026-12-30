"""Stdio transport entry point (ADR-0003, ADR-0004)."""

from __future__ import annotations

import asyncio
from pathlib import Path

from mcp.server.stdio import stdio_server

from lab.records import DEFAULT_STAGING_PATH, Transport
from lab.server.app import LabServerConfig, create_lab_server


async def serve_stdio(
    *,
    staging_path: Path = DEFAULT_STAGING_PATH,
    remote: bool = False,
) -> None:
    """Run the low-level MCP server over stdio (dual-era: 2026-07-28 + 2025-11-25)."""
    config = LabServerConfig(
        transport=Transport.STDIO,
        staging_path=staging_path,
        remote=remote,
    )
    server, _state = create_lab_server(config)
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def run_stdio_sync(
    *,
    staging_path: Path = DEFAULT_STAGING_PATH,
    remote: bool = False,
) -> None:
    """Blocking wrapper to launch the stdio server."""
    asyncio.run(serve_stdio(staging_path=staging_path, remote=remote))
