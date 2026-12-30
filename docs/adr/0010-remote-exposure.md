# ADR-0010: Restrict and authenticate remote exposure

- Status: Accepted
- Date: 2026-12-29
- Source: seed manifest v0.2

## Context

Claude.ai and Claude Desktop (remote connectors) need a public HTTPS address. A tunnel exposes a local server to the internet.

## Decision

Require authentication, expose probe tools only, and close the tunnel after each session. The server has no access to the vault or other personal files.

## Consequences

- The authentication method must be one the client supports; verify per client before exposing.
- A client that cannot authenticate is logged `not_testable` rather than tested on an open endpoint.

## Alternatives considered

Permanent public hosting; unauthenticated short-lived tunnel.

## Revisit when

Delivery to messaging apps needs a long-lived endpoint.
