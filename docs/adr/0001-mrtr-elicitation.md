# ADR-0001: Elicitation over MRTR is the primary mechanism

- Status: Accepted
- Date: 2026-12-29
- Source: seed manifest v0.2

## Context

Spec 2026-07-28 delivers server questions through Multi Round-Trip Requests (MRTR): the server returns `input_required` and the client repeats the call with the answers. Spec 2025-11-25 and earlier use server-initiated `elicitation/create`, which some clients still speak.

## Decision

Test elicitation over MRTR as the primary path. Keep the older path as a compatibility check.

## Consequences

- A call without the `elicitation` capability gets a plain result and is logged `not_declared`.
- State carried between rounds comes back from the client, so validate it as untrusted input. Check the spec's integrity requirements before coding.
- A retried call must not repeat a side effect.

## Alternatives considered

MRTR only (hides older clients); legacy only (builds on the superseded path).

## Revisit when

A client in the testing queue can only be served by a third mechanism.
