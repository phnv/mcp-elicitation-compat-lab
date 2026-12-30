# Implementation Plan: Elicitation Compatibility Lab

**Branch**: `001-elicitation-compat-lab` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

## Summary

Build a small deterministic Python MCP server, a guided manual-test CLI (`lab`), an append-only evidence store, a generated compatibility matrix, and a separate, reusable confirmation-patterns package. The server is written on the **official `mcp` Python SDK, 2.x, using its low-level server API directly** (owner instruction: plain `mcp` library, not FastMCP and not the high-level `MCPServer` wrapper, at least for now). The low-level API gives exact control over declared capabilities, `input_required` results and raw wire behavior, which is what a compatibility probe must observe (ADR-0004, ADR-0001). **No agentic framework is used**: the server calls no model (ADR-0004), so LangChain/LangGraph are not needed. If one is ever needed (for example, a Dayo-side consumer), LangChain/LangGraph is the chosen family, outside this repo's scope.

Work is sequenced by milestones M0–M7 (ADRs per milestone in `docs/MILESTONES.md`), with a mandatory stop after M1. Every decision below cites its ADR.

## Technical Context

**Language/Version**: Python 3.12 (ADR-0013 fixes CI on 3.12; ADR-0004)

**Primary Dependencies**: official `mcp` SDK 2.x low-level server API (ADR-0004); Pydantic (ADR-0004); `uvicorn`/`starlette` only as pulled in by the SDK's Streamable HTTP transport, reused for the F3 page (no extra web framework); stdlib `argparse` for the CLI. Dev: `ruff`, `mypy` with the Pydantic plugin, `pytest`, `pytest-asyncio` (ADR-0013). Not used: FastMCP, `MCPServer`, LangChain, LangGraph, any LLM API, database.

**Storage**: Files only: `results/runs/*.jsonl` (append-only), generated `COMPATIBILITY.md` (ADR-0004, ADR-0006)

**Testing**: `pytest` with an in-process SDK client against the server; AST/import test for the patterns boundary (ADR-0005, ADR-0008, ADR-0013). No test launches or drives any IDE or chat app (ADR-0005).

**Target Platform**: Linux/WSL; Windows-side clients launch the server through `wsl.exe` (ADR-0004)

**Project Type**: Single Python project: library + server + CLI

**Performance Goals**: Automated suite under 60 s (SC-005); `server/discover` and not-declared results within 5 s (SC-006, ADR-0003)

**Constraints**: Deterministic; no network calls except the optional owner-controlled tunnel; remote exposure authenticated, probe tools only, closed after each session (ADR-0010); forms never ask for secrets (ADR-0006); `uv.lock` updates manual (ADR-0013)

**Scale/Scope**: 6 mandatory clients (8 queued total) + Inspector control (ADR-0009); cases E01–E08 (with sub-cases), C01, F1–F5; one owner

### Open technical unknowns (resolved by M0 verification, not assumed)

Recorded in [research.md](./research.md) with verification status. None blocks planning; each blocks the milestone that depends on it (ADR-0004: read current docs, do not write the API from memory).

| Unknown | Gate |
|---|---|
| Exact low-level API in `mcp` 2.x to return `input_required` and receive `inputResponses`/`requestState` | M0 → M1 |
| How 2.x exposes per-request declared capabilities and protocol version to a handler | M0 → M1 |
| Whether the low-level server also serves legacy `elicitation/create` for 2025-11-25 clients | M0 → M1 |
| Name and shape of the model-completion capability a client declares for C01 | M2 (ADR-0012: never assumed) |
| Integrity requirements for `requestState` in the spec | M1 (ADR-0001) |
| Auth methods Claude.ai and Claude Desktop accept for remote connectors | M4 (ADR-0010) |

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1 design.*

| Principle | Status | How the plan complies |
|---|---|---|
| I. ADRs binding | Pass | Each decision cites an ADR; no ADR edited; the stale `docs/adr/README.md` is the owner's to fix |
| II. Elicitation over MRTR primary | Pass | E01–E08 implemented on MRTR first, legacy path as compatibility check; both transports and versions (ADR-0001, 0003) |
| III. Model request / instructed action never confirmation | Pass | Qualification rule lives in the patterns package and is tested; C01 and F5 in separate matrix columns; no `sampling/createMessage` code (ADR-0012) |
| IV. Manual client testing only | Pass | Tests in-process only; `lab next` guides the owner; CI has no client steps (ADR-0005, 0011, 0013) |
| V. Evidence decides verdicts | Pass | Append-only records, derived verdicts, generated matrix, redaction scan (ADR-0006, 0011) |
| VI. Fallbacks first-class | Pass | F1–F5 implemented and tested in M1/M2 (ADR-0007, 0012) |
| VII. Patterns module isolated | Pass | Separate top-level package `confirm_patterns`, AST test in CI (ADR-0008, 0013) |
| VIII. Small, deterministic, safe | Pass | No LLM/DB/framework beyond the SDK; FastMCP, `MCPServer`, LangChain absent; auth + probe-only for remote (ADR-0004, 0010) |

**Post-design re-check**: Pass. No complexity violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-elicitation-compat-lab/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── mcp-tools.md
│   ├── cli.md
│   ├── run-record.schema.json
│   └── patterns-api.md
├── checklists/requirements.md
└── tasks.md                  # created by /speckit-tasks
```

### Source Code (repository root)

```text
pyproject.toml, uv.lock
src/
├── lab/                         # everything lab-specific
│   ├── server/
│   │   ├── app.py               # low-level mcp Server wiring, tool registry
│   │   ├── stdio.py  http.py    # transports (ADR-0003)
│   │   ├── auth.py              # bearer token (+ OAuth shim only if M4 needs it) (ADR-0010)
│   │   ├── probes_capabilities.py
│   │   ├── probes_elicitation.py   # E01–E08 (ADR-0001)
│   │   ├── probes_model_request.py # C01 (ADR-0012)
│   │   ├── probes_fallback.py      # F1–F5 (ADR-0007, 0012)
│   │   └── page.py              # F3 confirmation page, one-time links
│   ├── cases.py                 # case/sub-case registry, expected outcomes, prompts
│   ├── records.py               # run/assessment models, append-only store, redaction
│   ├── verdict.py               # verdict derivation (ADR-0011)
│   ├── matrix.py                # COMPATIBILITY.md generator (ADR-0006, 0012)
│   └── cli/                     # `lab next`, `lab matrix`, `lab check`, `lab serve`, `lab strategies`
└── confirm_patterns/            # reusable, imports nothing from lab (ADR-0008)
    ├── strategy.py  qualify.py  models.py
tests/
├── server/        # in-process client tests per case/pattern
├── records/  matrix/  cli/   # pure-function tests, no clients
└── boundary/      # AST test: confirm_patterns imports no lab code (ADR-0008, 0013)
results/runs/*.jsonl            # evidence (ADR-0006)
COMPATIBILITY.md                # generated
PROTOCOL.md  README.md
.github/workflows/ci.yml        # ADR-0013
```

**Structure Decision**: single project with two top-level packages. `confirm_patterns` is the only code intended for Dayo; `lab` depends on it, never the reverse (ADR-0008).

## Key Design Decisions

1. **Low-level official SDK (owner direction; ADR-0004).** `mcp.server.lowlevel.Server` registers list/call tool handlers; the lab builds its own result shapes. A probe must control `input_required` payloads, capability reads and error paths exactly; decorators that hide them would hide the behavior under test. Revisit if M0 shows the low-level API cannot express MRTR (ADR-0004 "revisit when").
2. **Staged observation → single committed run record (ADR-0006, 0011).** The server appends a raw *staged observation* line to a gitignored local staging file (`.lab-staging/observations.jsonl`) using an advisory file lock. When `lab next` matches it (or records `x`/`h`), it merges server-derived fields with the owner's answers (`ui_rendered`, `human_answered`, note, derived verdict, optional override) and appends **one complete, immutable `RunRecord` line** to `results/runs/<client-slug>.jsonl` (server fields are `null` for `x`/`h`). Lines are never rewritten, so re-runs and overrides stay in append-only history while `results/runs/*.jsonl` strictly obeys one JSON line per run.
3. **Run matching (ADR-0011).** The CLI records when the prompt is shown and watches `.lab-staging/observations.jsonl` for an observation matching client name, sub-case and `timestamp >= prompt_shown_at`. Works for stdio servers started by the client because all processes append to the same local staging file (advisory lock, one JSON line per write).
4. **Sub-cases (clarification 1).** Registry holds `E01_code`, `E01_pure`, `E04_decline`, `E04_cancel`, `E05_10s/80s/100s/240s`; the matrix collapses to parent columns, `partial` on mixed results. Rows are `(client, surface, transport, protocol_version)`; latest run per sub-case wins (clarification 2, ADR-0003).
5. **F3 flow (clarification 3, ADR-0007).** Default: `probe_fallback("F3")` returns a one-time link; `commit` verifies the recorded click. The page lives in the HTTP server; over stdio the server process starts a loopback listener for it (ADR-0007). Link is single-use and expires. If a client breaks the two-step flow, M3/M4 add alternative completion flows (synchronous wait, one-way click) as new sub-cases and record findings (spec FR-009).
6. **Remote auth (clarification 4, ADR-0010).** Static bearer token (random per session, never committed); remote mode exposes probe tools only and has no tools touching files outside `results/`. OAuth 2.1 shim added in M4 only if Claude.ai or Claude Desktop requires it.
7. **State integrity (ADR-0001).** `requestState` is HMAC-signed with a per-process key and validated on retry; side effects (F2 commit) are idempotent per token.
8. **Qualification rule in one place (ADR-0007, 0012).** `confirm_patterns.qualify` encodes: elicitation qualifies; F1, F5, C01 never; F2 only with forced approval; F3 only without browser/HTTP tool; F4 per recorded settings. Matrix and strategy both read it.
9. **CI (ADR-0013).** One read-only workflow; lint/mypy/pytest in M0; schema validation, matrix drift and redaction scan in M1.

## Milestone Mapping

| Milestone | Plan scope | ADRs |
|---|---|---|
| M0 | `uv` project, layout, CI lint/mypy/smoke, research.md verification, server starts | 0004, 0012, 0013 |
| M1 | capabilities probe, E01, E04, F1, `submit_answer`, both versions and transports, records, `lab next`, matrix, tests, README/PROTOCOL; **stop for owner review** | 0001, 0003, 0006, 0008, 0011 |
| M2 | E02, E03, E05–E08, C01, F2–F5, `commit`, page | 0006, 0007, 0008, 0012 |
| M3–M5 | Owner runs; harness fixes only; remote auth in M4 | 0005, 0009, 0010 |
| M6 | Messaging round trips through OpenClaw; sender-identity check | 0007, 0010 |
| M7 | Strategy data and docs in `confirm_patterns`, Dayo recommendation citing run IDs | 0007, 0008 |

## Complexity Tracking

None. No principle violations; no structure beyond ADR-0004's minimum.
