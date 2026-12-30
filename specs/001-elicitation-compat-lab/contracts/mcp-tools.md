# Contract: MCP tool surface

Registered with the low-level official SDK server (ADR-0004). Remote mode exposes only these tools and nothing that touches files outside `results/` (ADR-0010). Exact wire field names for `input_required` come from the official spec, verified in M0.

| Tool | Arguments | Behavior |
|---|---|---|
| `probe_capabilities` | none | Returns and records protocol version, client name/version, raw declared capabilities. |
| `probe_elicitation` | `case_id` ∈ E01_code, E01_pure, E02, E03, E04_decline, E04_cancel, E05_*, E06, E07, E08 | Runs one case. 2026-07-28: returns `input_required`, validates `requestState`, completes on retry. 2025-11-25: legacy server-initiated request. No elicitation capability → plain text result, record `not_declared`, no request sent (ADR-0001). |
| `probe_model_request` | `case_id` = C01 | Only if a model-completion capability is declared; records the capability as sent; checks structure of the answer only; otherwise `not_declared` (ADR-0012). |
| `probe_fallback` | `pattern_id` ∈ F1–F5 | F1 returns the question for the model to relay; F2 returns preview + one-time token; F3 returns a one-time link; F4 exposes a destructive-annotated `commit`; F5 returns instructions only (ADR-0007, 0012). |
| `submit_answer` | `run_id`, `answer` | Completes an F1 round. Never counts as confirmation. |
| `commit` | `token` | Completes F2 (and F3 click verification, F4). Annotated `destructiveHint: true`. Idempotent per token (ADR-0001). |

## Result rules

- Every call appends exactly one observation record, including failures and `not_declared`.
- Elicitation forms include a random short code field (not for `E01_pure`) and never any secret field (ADR-0006).
- Unchecked/missing booleans are "no".
- Tools never perform a file write; "confirmation" outcomes only inform strategy.

## HTTP

- `/mcp` Streamable HTTP endpoint; `server/discover` answered without session setup (ADR-0003).
- `/confirm/<token>` F3 page: GET shows the question, POST records the click; single use, expiring (ADR-0007).
- Remote mode: `Authorization: Bearer <token>` required on both; refused otherwise (ADR-0010).

