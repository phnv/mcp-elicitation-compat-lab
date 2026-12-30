"""Streamable HTTP transport entry point (ADR-0003, ADR-0004)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import uvicorn
from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from lab.records import DEFAULT_STAGING_PATH, Transport
from lab.server.app import LabServerConfig, LabServerState, create_lab_server


async def _health_endpoint(request: Request) -> JSONResponse:
    _ = request
    return JSONResponse({"status": "ok", "server": "mcp-elicitation-compat-lab"})


def create_http_app(
    *,
    staging_path: Path = DEFAULT_STAGING_PATH,
    host: str = "127.0.0.1",
    remote: bool = False,
    extra_routes: list[Route] | None = None,
) -> tuple[Starlette, LabServerState]:
    """Build the Streamable HTTP Starlette ASGI app mounted at `/mcp`."""
    config = LabServerConfig(
        transport=Transport.HTTP,
        staging_path=staging_path,
        remote=remote,
    )
    server, state = create_lab_server(config)
    routes: list[Route] = [Route("/health", _health_endpoint, methods=["GET"])]
    if extra_routes:
        routes.extend(extra_routes)
    app = server.streamable_http_app(
        streamable_http_path="/mcp",
        host=host,
        custom_starlette_routes=routes,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["Mcp-Session-Id", "MCP-Protocol-Version"],
    )
    return app, state


def run_http_sync(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    staging_path: Path = DEFAULT_STAGING_PATH,
    remote: bool = False,
    log_level: str = "warning",
) -> None:
    """Run the Streamable HTTP server with uvicorn."""
    app, _state = create_http_app(
        staging_path=staging_path,
        host=host,
        remote=remote,
    )
    uvicorn_config: dict[str, Any] = {
        "host": host,
        "port": port,
        "log_level": log_level,
    }
    uvicorn.run(app, **uvicorn_config)
