# Research: Elicitation Compatibility Lab

Status key: **Verified** (checked against installed official `mcp` 2.4.1 / `mcp-types` 2.4.1 SDK and official spec summaries), **Reported** (secondary source or seed manifest, not yet verified), **Open**. Per ADR-0004 and the constitution, M0 verified R1–R3 and R5 against `mcp` 2.4.1 before coding; R4 and R10 remain Open by design until M3–M5/M4 evidence.

## R1. SDK flavor

- **Decision**: Official `mcp` Python SDK 2.x (`mcp==2.4.1`, `mcp-types==2.4.1`), **low-level server API** (`mcp.server.lowlevel.Server`); no FastMCP, no high-level `MCPServer`; no LangChain/LangGraph (ADR-0004; owner instruction 2026-12-30).
- **Rationale**: The probe must control exact result shapes (`InputRequiredResult`), read per-request capabilities, and fail visibly. High-level decorators abstract those away. No model is called, so no agent framework applies.
- **Alternatives**: FastMCP / `MCPServer` (hides wire behavior; owner declined for now); TypeScript SDK (rejected in ADR-0004); LangGraph (no LLM calls to orchestrate).
- **Status**: **Verified** (2026-12-30). `mcp.server.lowlevel.Server(name, on_list_tools=..., on_call_tool=...)` returns `CallToolResult | InputRequiredResult`, provides `run()` (stdio dual-era loop), `streamable_http_app()` (Streamable HTTP with `custom_starlette_routes`, `token_verifier`, `auth`), built-in `server/discover` handler, and `server.middleware`. Verified over real stdio subprocesses (both `auto` → `2026-07-28` and `legacy` → `2025-11-25`) and in-process `mcp.Client(server)`. ADR-0004 "revisit when" is not triggered.

## R2. Protocol facts (2026-07-28)

- **Verified** (2026-12-30, against `mcp-types==2.4.1` `_v2026_07_28` and SEP-2322 / SEP-2577):
  - **MRTR (SEP-2322)**: `InputRequiredResult` carries `resultType: "input_required"` (required), `inputRequests: dict[str, InputRequest] | None` and `requestState: str | None` (at least one required). `CallToolRequestParams` carries `inputResponses: dict[str, InputResponse] | None` and `requestState: str | None`.
  - **Elicitation request/result**: `ElicitRequest(method="elicitation/create", params=ElicitRequestFormParams | ElicitRequestURLParams)`; response is `ElicitResult(action="accept"|"decline"|"cancel", content=...)`.
  - **Per-request envelope (`RequestMetaObject`, `_meta`)**: carries `io.modelcontextprotocol/clientCapabilities` (required), `io.modelcontextprotocol/protocolVersion` (required), and optional `io.modelcontextprotocol/clientInfo`. Low-level handlers access these via `ctx.protocol_version`, `ctx.session.client_capabilities`, `ctx.session.client_params` (and `ctx.meta`).
  - **`server/discover`**: built into `Server._handle_discover`, returning `DiscoverResult(supported_versions=['2026-07-28'], capabilities=..., instructions=...)` without handshake/session setup.
  - **Deprecations (SEP-2577)**: initialize-era roots, sampling, and logging are deprecated; `initialize` handshake and `Mcp-Session-Id` are replaced by per-request envelopes on `2026-07-28`.
- **Status**: **Verified**.

## R3. Legacy path (2025-11-25)

- **Verified** (2026-12-30): `Server.run()` invokes `serve_dual_era_loop`, which serves **both** legacy handshake (`2025-11-25`) and modern per-request (`2026-07-28`) on the same low-level `Server` instance, selected by the client's first request. On `2025-11-25`, server-initiated elicitation uses `ctx.session.elicit_form(...)` / `ctx.session.elicit_url(...)`. In tests, `mcp.Client(server, mode="legacy")` forces `2025-11-25` and `mode="2026-07-28"` (or `"auto"`) uses `2026-07-28`.
- **Status**: **Verified**.

## R4. Model request (C01)

- **SDK observation (2026-12-30, reported in T007)**: In `mcp-types==2.4.1` (`_v2026_07_28`), `InputRequest` inside `InputRequiredResult.inputRequests` is `CreateMessageRequest | ListRootsRequest | ElicitRequest`, where `CreateMessageRequest` still uses `method="sampling/createMessage"` as the MRTR carrier payload, and `ClientCapabilities` has `sampling` plus `extra="allow"`. Per ADR-0012, initialize-era server-initiated `sampling/createMessage` is never sent, and C01's client capability name is **never assumed**: `probe_capabilities` records raw declared capabilities and C01 consults an initially empty mapping table until observed in M3–M5.
- **Status**: **Open** by design (ADR-0012); resolved from client evidence in M3–M5.

## R5. State integrity

- **Verified** (2026-12-30): `mcp.server.request_state` provides `RequestStateBoundary(RequestStateSecurity.ephemeral(), default_audience=...)` middleware for low-level `Server` (`server.middleware.append(...)`). It seals outgoing `requestState` with AES-256-GCM under an ephemeral per-process key and verifies expiry, request binding, audience, and principal on inbound retries (returning JSON-RPC `-32602 "Invalid or expired requestState"` on tamper/expiry).
- **Decision**: Attach `RequestStateBoundary` at the server middleware boundary AND include an HMAC-signed/structured payload (`case_id`, `run_id`, `round`, `nonce`) validated in `src/lab/server/state.py` (with anti-replay tracking for completed rounds/tokens) so both wire tamper and replay are caught cleanly.
- **Status**: **Verified**.

## R6. Evidence storage

- **Decision**: server appends raw staged observations to gitignored `.lab-staging/observations.jsonl` (advisory file lock, one JSON line per write); `lab next` merges observation + owner answers and appends one complete `RunRecord` JSON line per run to `results/runs/<client-slug>.jsonl` (ADR-0006, 0011, 0013). Matrix derived on demand and committed.
- **Alternatives**: two-record split in `results/runs/*.jsonl` (violates ADR-0006 one-line-per-run); single mutable file (loses history); SQLite (forbidden, ADR-0004).

## R7. Run matching for `lab next`

- **Decision**: match on client name from client info, sub-case id and timestamp ≥ prompt-shown time; ignore others (ADR-0011). The record includes surface/OS/model supplied once per session by the CLI (client-reported values are untrusted for model).
- **Risk**: two clients with the same client name (e.g., Claude Code via VS Code vs terminal). Mitigation: the CLI session pins client + surface and the owner confirms in the first prompt; ambiguity prompts a one-line choice.

## R8. F3 page over stdio

- ADR-0007 requires a served page even when MCP uses stdio. **Decision**: the server starts a loopback HTTP listener on demand; the link host is configurable (for phones, a tunnel URL, M6). One-time token, short expiry, single use.

## R9. CLI library

- **Decision**: stdlib `argparse` plus raw `input()`/`select`, to keep the dependency set minimal (ADR-0004). Raw single-key `x`/`h` while waiting uses `termios` on Linux.

## R10. Remote auth

- **Decision**: static bearer token first (`Server.streamable_http_app(token_verifier=..., auth=...)` or Starlette auth middleware, verified available in `mcp` 2.4.1); OAuth 2.1 only if Claude.ai or Claude Desktop requires it (clarification 4, ADR-0010).
- **Status**: **Open** for M4 (which auth methods Claude.ai and Claude Desktop accept; T083).

## R11. CI (ADR-0013)

- One job, Python 3.12, `uv sync --frozen`, ruff check/format, mypy, pytest, run-file schema validation, matrix drift, redaction scan. Read-only permissions, pinned actions, Dependabot `github-actions` only.

## R12. Prior art

- Manifest §12 lists repositories; check licenses before reusing any code (none reused by default).
