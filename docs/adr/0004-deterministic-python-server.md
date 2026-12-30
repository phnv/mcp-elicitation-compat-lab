# ADR-0004: Small deterministic server on Python and the official SDK

- Status: Accepted
- Date: 2026-12-29
- Source: seed manifest v0.2

## Context

Results must reflect client behavior, not server or model variation. The server must run on Linux/WSL, including from Windows-side clients through `wsl.exe`.

## Decision

Python, `uv`, official `mcp` SDK 2.x and Pydantic. No LLM API calls, third-party services, database, plugin system or dashboard.

## Consequences

- The coding agent reads current SDK docs and does not write the API from memory.
- Results are files in the repo.

## Alternatives considered

TypeScript SDK; a third-party framework.

## Revisit when

The official SDK cannot express a required case.
