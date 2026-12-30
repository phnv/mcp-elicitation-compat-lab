# Data Model

All records are Pydantic models, serialized as one JSON object per line (ADR-0004, ADR-0006). Committed files in `results/runs/*.jsonl` are append-only and hold **one complete JSON line per run**; nothing is rewritten (spec: Run record immutable).

## Case registry (static, in code)

| Field | Notes |
|---|---|
| `case_id` | `E01_code`, `E01_pure`, `E02`, `E03`, `E04_decline`, `E04_cancel`, `E05_10s`, `E05_80s`, `E05_100s`, `E05_240s`, `E06`, `E07`, `E08`, `C01`, `F1`–`F5` |
| `parent` | `E01`, `E04`, `E05`, else the id itself (matrix column) |
| `kind` | `elicitation` \| `model_request` \| `fallback` |
| `expected_action` | e.g. `accept`, `decline`, `cancel` (a requested decline is success, ADR-0011) |
| `prompt_template` | exact text the CLI prints for the owner to paste |
| `needs_http` | whether the CLI must start the HTTP server |
| `can_model_answer_alone` | F1 yes, F2 unless approval, F3 not without browser tools, F4 depends, F5 yes, C01 yes |
| `counts_as_confirmation` | derived by `confirm_patterns.qualify` |

## Staged observation (ephemeral, written by the server to `.lab-staging/observations.jsonl`, gitignored)

`schema_version` (int), `run_id` (ULID, unique), `timestamp` (UTC), `case_id`, `client_name`, `client_version` (`string|null`), `protocol_version` (raw string reported by client, e.g. `"2026-07-28"`, `"2025-11-25"`), `transport` (`stdio|http`), `declared_capabilities` (raw object, as sent), `request_sent` (bool), `action` (`accept|decline|cancel|none|error`), `content_valid` (`bool|null`), `code_matched` (`bool|null`), `elapsed_ms` (`int >= 0`), `error` (`string|null`), `rounds` (`int >= 0`), `model_capability_seen` (`object|null`, C01 only).

Validation: `run_id` unique; `elapsed_ms >= 0`; `rounds >= 0`; no secret-typed fields exist; token/home-path redaction applied before write (ADR-0006).

## Run record (committed, one JSON line per run in `results/runs/<client-slug>.jsonl`, written by `lab next`)

Merges the matched `Staged observation` with owner-entered assessment fields into one flat JSON line matching `contracts/run-record.schema.json`:

`schema_version` (int), `run_id` (ULID from observation; fresh ULID for `x`/`h`), `date` (UTC date/timestamp), `case_id`, `client`, `client_version` (`string|null`), `surface`, `os`, `model` (`string|null`), `transport` (`stdio|http|null`), `protocol_version` (`string|null`), `declared_capabilities` (`object|null`), `model_capability_seen` (`object|null`, C01 only), `request_sent` (`bool|null`), `ui_rendered` (`bool|null`), `action` (`accept|decline|cancel|none|error|null`), `content_valid` (`bool|null`), `code_matched` (`bool|null`), `human_answered` (`bool|null`), `fallback_skipped_person` (`bool|null`), `client_settings` (object, e.g. approval mode for F4/E08), `rounds` (`int >= 0|null`), `elapsed_ms` (`int >= 0|null`), `error` (`string|null`), `source` (`run|nothing_reached|hang`), `derived_verdict` (verdict enum), `override_verdict` (`verdict enum|null`), `override_reason` (`string|null`), `verdict` (effective verdict = `override_verdict` if present, else `derived_verdict`), `notes` (string).

Rules:
- `not_testable` (derived or override) requires non-empty `notes` (ADR-0006).
- `source` in `nothing_reached` | `hang` leaves server-derived fields `null` and puts the reason in `notes` (ADR-0011).
- Token and home-path redaction applied before write (ADR-0006).

## Verdict derivation (ADR-0011, ADR-0006, ADR-0012)

| Case kind / Input | Verdict |
|---|---|
| Elicitation: no elicitation capability declared | `not_declared` |
| Elicitation: expected action observed, content valid, UI rendered, (`code_matched` true where applicable) | `works` |
| Elicitation: action observed but content invalid/empty, or rendered but wrong action, or error | `declared_but_broken` |
| Model request (`C01`): no model-completion capability declared | `not_declared` |
| Model request (`C01`): capability declared and model answer passes structure check (`ui_rendered: null`, `human_answered: false`; never confirmation) | `works` |
| Model request (`C01`): capability declared but answer fails structure check or errors | `declared_but_broken` |
| Fallbacks (`F1`–`F5`): expected round completes (`submit_answer`, `commit`, link click, or instruction followed; if model skipped person, record `fallback_skipped_person: true`, `human_answered: false` — never confirmation where unqualified) | `works` |
| Fallbacks (`F1`–`F5`): round fails, errors, or link/token breaks | `declared_but_broken` |
| Multi-variant parent (`E01`, `E04`, `E05`): some sub-cases pass, some fail (collapsed at matrix level) | `partial` |
| Any case: nothing reached server (`x`) or client hang (`h`) | `declared_but_broken` unless owner overrides; reason in `notes` |
| Any case: cannot be tried (auth unsupported, no phone-reachable URL, surface missing) | `not_testable` + non-empty `notes` |
| Any case: no run recorded | `untested` |

## Matrix row and cell (derived)

Row key: `(client, surface, transport, protocol_version)`. Cell: effective `verdict` of the latest `Run record` per sub-case, collapsed to parent; links to run IDs. Columns: E01–E08 | **C01** | F1–F5 where C01 and F5 sit in a visibly separate "model answer, never confirmation" group (ADR-0012).

## Session state (derived, not stored)

Progress and resume position are computed from existing `Run record` lines for the chosen client row; no state file exists, which makes resume after quit trivial (ADR-0011).

## Confirmation strategy (patterns package, data)

`ClientStrategy`: `client_key`, `ordered_methods` (first choice → fallbacks), `refuse_when`, `evidence_run_ids` (non-empty in M7). Built in M7 from matrix data (ADR-0008).

## F3 confirmation link (in memory)

`token`, `created_at`, `expires_at` (expired → refused), `used` (`bool`, single use → second use refused), `case_run_id`. Single use; expired or used → refused (ADR-0007).
