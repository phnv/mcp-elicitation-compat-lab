"""`lab` CLI entry point (ADR-0011, contracts/cli.md)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lab",
        description="MCP Elicitation Compatibility Lab CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_next = sub.add_parser("next", help="Guided manual test session for one client")
    p_next.add_argument("--client", required=True, help="Client name (e.g. inspector, claude-code)")
    p_next.add_argument("--surface", default=None, help="Client surface (e.g. web, terminal, ide)")
    p_next.add_argument("--transport", choices=["stdio", "http"], default=None)
    p_next.add_argument("--protocol", default=None, help="Expected protocol version")
    p_next.add_argument("--os", dest="os_name", default=None, help="OS label")
    p_next.add_argument("--model", default=None, help="Model name if applicable")
    p_next.add_argument("--redo", default=None, help="Re-run one specific sub-case ID")
    p_next.add_argument("--port", type=int, default=8765, help="Local HTTP port when needed")
    p_next.add_argument("--all-cases", action="store_true", help="Include unimplemented cases")

    p_matrix = sub.add_parser("matrix", help="Regenerate COMPATIBILITY.md from run records")
    p_matrix.add_argument("--runs-dir", default="results/runs")
    p_matrix.add_argument("--output", default="COMPATIBILITY.md")

    p_check = sub.add_parser("check", help="Validate run records, matrix drift, and redaction")
    p_check.add_argument("--runs-dir", default="results/runs")
    p_check.add_argument("--matrix", default="COMPATIBILITY.md")

    p_serve = sub.add_parser("serve", help="Run the MCP probe server")
    p_serve.add_argument("--transport", choices=["stdio", "http"], default="stdio")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8765)
    p_serve.add_argument("--remote", action="store_true", help="Enable remote auth + probe-only")
    p_serve.add_argument("--staging", default=".lab-staging/observations.jsonl")

    p_strat = sub.add_parser("strategies", help="Draft confirm_patterns strategies (M7)")
    p_strat.add_argument("--runs-dir", default="results/runs")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "serve":
        from lab.cli.serve import run_serve

        return run_serve(args)
    if args.command == "next":
        from lab.cli.next import run_next

        return run_next(args)
    if args.command == "matrix":
        from lab.cli.check import run_matrix

        return run_matrix(args)
    if args.command == "check":
        from lab.cli.check import run_check

        return run_check(args)
    if args.command == "strategies":
        print("`lab strategies` is implemented in M7 after real client evidence is collected.")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
