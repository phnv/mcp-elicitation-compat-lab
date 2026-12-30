# ADR-0007: Fallback patterns are tested as first-class

- Status: Accepted
- Date: 2026-12-29
- Source: seed manifest v0.2

## Context

Elicitation will fail in some clients. Some substitutes let the model answer without the person.

## Decision

Test F1 (model asks in chat, calls `submit_answer`), F2 (preview token, then `commit`), F3 (confirmation link) and F4 (client approval prompt on a destructive-annotated `commit`). A pattern the model can satisfy alone does not count as confirmation for file writes.

## Consequences

- F1 never qualifies for writes. F2 qualifies only where the client forces approval of `commit`.
- F3 is safe only if the model has no browser or HTTP tool; it needs a served page even when MCP runs over stdio.
- F4 depends on client settings, so record them.

## Alternatives considered

Elicitation only, refusing writes elsewhere.

## Revisit when

Every queued client passes elicitation.

## Update

Fallback F5 (instructed action) is added by ADR-0012. It cannot satisfy write confirmation.
