# ADR-0002: Sampling is out of scope

- Status: Superseded by ADR-0012
- Date: 2026-12-29
- Source: seed manifest v0.2

## Context

Sampling is deprecated in 2026-07-28 (SEP-2577), with at least 12 months before removal. The lab's server calls no model. The replacement is defined in ADR-0012.

## Decision

Do not implement or test sampling.

## Consequences

- Matrix and patterns cover elicitation and fallbacks only.
- Dayo Notes Writer gets no evidence here to justify relying on sampling.

## Alternatives considered

A small observational sampling test (rejected: effort on a deprecated feature).

## Revisit when

The deprecation is reversed.
