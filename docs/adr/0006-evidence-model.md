# ADR-0006: Only logged, versioned observations set a verdict

- Status: Accepted
- Date: 2026-12-29
- Source: seed manifest v0.2

## Context

A declared capability can still fail, and docs and issue reports go out of date.

## Decision

Each run is one JSON line with client, version, OS, model, surface, transport, protocol, declared capabilities, outcome and verdict (`works`, `partial`, `declared_but_broken`, `not_declared`, `not_testable`, `untested`). `COMPATIBILITY.md` is generated from these files, never edited by hand. Elicitation cases show a random code the person types back.

## Consequences

- `not_testable` needs a reason in `notes`.
- The code is evidence only for elicitation. In fallbacks the model may see the question and any code, so the tester records `human_answered`.
- A pure-confirmation variant without the text field is also run.
- Tokens and home paths are redacted before commit. Forms never ask for secrets.

## Alternatives considered

Trusting declared capabilities; a hand-kept matrix.

## Revisit when

Runs cannot be reproduced from what is recorded.
