# ADR-0011: Guided manual testing with `lab next`

- Status: Accepted
- Date: 2026-12-29
- Source: owner's approval of the proposed flow
- Extends: ADR-0005, ADR-0006

## Context

Testing is manual and repeated across many clients and cases. Recording must take little effort and attention, or results get skipped.

## Decision

One command per session, `uv run lab next --client <name>`, resumes at the next unrecorded case, starts the HTTP server if needed, prints the prompt to paste, waits for the run, asks two yes/no questions plus an optional note, saves and regenerates the matrix. `x` records that nothing reached the server, `h` records a hang.

## Consequences

- The tester never types run IDs or edits JSON.
- The CLI must match a run to the current client and case, including runs written by a stdio server the client started. It ignores older runs.
- Records from `x` and `h` have no server data, so those fields are empty and the reason is in `notes`.
- The CLI derives the verdict against the case's expected outcome; the tester can override it.

## Alternatives considered

A separate note command using run IDs; hand-edited files; recording through a tool in the client chat (fails when the client is what is broken).

## Revisit when

The flow proves slow or confusing during the Inspector control or the first client.
