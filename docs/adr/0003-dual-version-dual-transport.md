# ADR-0003: Support both protocol versions and both transports from Phase 1

- Status: Accepted
- Date: 2026-12-29
- Source: seed manifest v0.2

## Context

Clients differ in protocol version and transport. Claude.ai and Claude Desktop (remote connectors) are documented for remote servers; local IDE clients and Claude Desktop (local config) commonly launch stdio servers.

## Decision

One server serves 2026-07-28 and 2025-11-25, over stdio and Streamable HTTP, from Phase 1. It answers `server/discover` quickly.

## Consequences

- Protocol version and transport are recorded on every run.
- Test combinations multiply; record what was run and leave the rest `untested`.

## Alternatives considered

stdio first, HTTP later (rejected: delays clients that need HTTP).

## Revisit when

Clients in the queue no longer use the older version.
