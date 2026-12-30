# ADR-0005: Client testing is manual

- Status: Accepted
- Date: 2026-12-29
- Source: seed manifest v0.2

## Context

Whether a person actually sees and answers a request is the thing under test.

## Decision

The owner runs every client test by hand. The coding agent never launches, drives or automates an IDE or chat app. Automated tests cover only the server, with an in-process SDK client.

## Consequences

- `PROTOCOL.md` must be a short, exact manual script.
- Passing automated tests says nothing about client compatibility.

## Alternatives considered

Agent-driven or UI-automated client tests (rejected by the owner).

## Revisit when

Re-testing volume makes manual runs impractical.
