"""`lab serve` command implementation (T041, ADR-0003, ADR-0010)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lab.server.http import run_http_sync
from lab.server.stdio import run_stdio_sync


def run_serve(args: argparse.Namespace) -> int:
    """Start the probe server on stdio or Streamable HTTP."""
    if getattr(args, "remote", False):
        print(
            "Error: `--remote` authenticated mode is implemented in M4 (US7) before "
            "Claude.ai and Claude Desktop remote testing (ADR-0010).",
            file=sys.stderr,
        )
        return 2

    staging_path = Path(args.staging)
    try:
        if args.transport == "stdio":
            run_stdio_sync(staging_path=staging_path, remote=False)
        elif args.transport == "http":
            run_http_sync(
                host=args.host,
                port=args.port,
                staging_path=staging_path,
                remote=False,
            )
        else:
            print(f"Unsupported transport: {args.transport}", file=sys.stderr)
            return 2
    except OSError as exc:
        print(f"Server could not start: {exc}", file=sys.stderr)
        return 3
    return 0
