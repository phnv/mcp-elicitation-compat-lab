# ADR-0009: Client queue: least to most likely to fail

- Status: Accepted
- Date: 2026-12-29
- Source: seed manifest v0.2

## Context

Claude Code, Claude Desktop, Claude.ai, LibreChat, Antigravity and OpenClaw are mandatory. VS Code and Open WebUI are also included. Ollama is dropped. The owner asked for this order.

## Decision

After the MCP Inspector control: 1 Claude Code, 2 VS Code, 3 Open WebUI, 4 Claude Desktop, 5 Claude.ai, 6 LibreChat, 7 Antigravity, 8 OpenClaw.

## Consequences

- The order is an estimate from docs and issues (2026-12-29), not a result.
- Early clients validate the harness. The riskiest mandatory clients are learned about last.

## Alternatives considered

Riskiest first, the usual meaning of fail-fast.

## Revisit when

Early results contradict the estimates, or a mandatory client's risk threatens the goal.
