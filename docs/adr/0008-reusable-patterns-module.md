# ADR-0008: Keep confirmation patterns separate from probes

- Status: Accepted
- Date: 2026-12-29
- Source: seed manifest v0.2

## Context

The final goal is elicitation and fallback patterns that plug into IDEs and chat platforms, first in Dayo Notes Writer.

## Decision

Confirmation logic lives in its own module. Probe tools call it. It depends on no probe, logging or client-specific code.

## Consequences

- Dayo can reuse the module without the lab.
- Client differences are expressed as data or a strategy order, informed by the matrix.

## Alternatives considered

Logic inside each probe tool.

## Revisit when

Integration with Dayo shows the interface does not fit.
