# Tasks: Elicitation Compatibility Lab

**Input**: Design documents from `/specs/001-elicitation-compat-lab/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/)

**Tests**: Required. Spec FR-032/FR-033 and the constitution demand a server test for every case and pattern (in-process SDK client only, ADR-0005). Within a story, write tests first and see them fail.

**Organization**: By user story. Milestone mapping: Setup = M0; Foundational + US1–US3 = M1 (**mandatory owner stop after M1**, ADR via MILESTONES); US4–US5 = M2; US6 = M3–M5; US7 = M4 (auth); US8 = M6; US9 = M7.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallelizable (different files, no incomplete dependencies)
- **[OWNER]**: manual task performed by the owner. The coding agent MUST NOT launch, drive or automate any IDE or chat app (ADR-0005). The agent only prepares material and fixes harness problems.
- `data-model.md` citations use `<record>.<field>` as written there; they replace repeating constraints.

---

## Phase 1: Setup (M0, ADRs 0004, 0012, 0013)

**Purpose**: Scaffold, verify protocol facts, minimal CI.

- [X] T001 Create the layout from plan.md (`src/lab/server/`, `src/lab/cli/`, `src/confirm_patterns/`, `tests/server|records|matrix|cli|boundary/`, `results/runs/.gitkeep`, `docs/` kept) with empty package `__init__.py` files, and add `.lab-staging/` to `.gitignore`
- [X] T002 Initialize the `uv` project in `pyproject.toml` (Python 3.12; deps: official `mcp` 2.x, `pydantic`; dev: `ruff`, `mypy` + Pydantic plugin, `pytest`, `pytest-asyncio`; console script `lab`); commit `uv.lock` (ADR-0004, ADR-0013). Do not add FastMCP, LangChain or any LLM client.
- [X] T003 [P] Configure `ruff` and `mypy` (strict, Pydantic plugin) in `pyproject.toml` (ADR-0013)
- [X] T004 [P] Create `.github/workflows/ci.yml` per ADR-0013 (one job, `ubuntu-latest`, Python 3.12, `contents: read`, concurrency cancel for PRs, third-party actions pinned by full SHA, `uv sync --frozen`, ruff check/format, mypy, pytest) and `.github/dependabot.yml` for `github-actions` only
- [X] T005 Verify protocol and SDK facts against the **official** spec and `mcp` 2.x docs; update every Open/Reported item in `specs/001-elicitation-compat-lab/research.md` (R1–R5, R10) to Verified, including exact `input_required`/`inputResponses`/`requestState` field names, `server/discover`, per-request capabilities, `requestState` integrity rules (ADR-0004, ADR-0001)
- [X] T006 Write a throwaway smoke script outside `src/` (or a pytest) that starts a minimal low-level `mcp` server over stdio and answers `tools/list`, to prove the low-level API works; record result in research.md R1 (ADR-0004)
- [X] T007 Report differences from `docs/MANIFEST.md` to the owner; if a decision changes, draft a new ADR proposal for owner approval (never edit an existing ADR) (ADR-0004, constitution I)
- [X] T008 [P] Add a trivial `tests/test_smoke.py` so CI's pytest step passes (ADR-0013)

**Checkpoint (M0 exit)**: server starts; differences reported.

---

## Phase 2: Foundational (blocks all stories; M1 base)

**Purpose**: Shared models, records, case registry, server skeleton.

- [X] T009 [P] Implement the case registry in `src/lab/cases.py`: all ids and parents from data-model.md `Case registry.case_id`, `Case registry.parent`, `Case registry.kind`, `Case registry.expected_action`, `Case registry.needs_http`, `Case registry.can_model_answer_alone`, `Case registry.counts_as_confirmation`, plus `prompt_template` (ADR-0011, ADR-0012)
- [X] T010 [P] Implement `src/confirm_patterns/models.py` and `qualify.py` with `Method` and `qualifies_for_write` per contracts/patterns-api.md; C01/F5/F1 never qualify (ADR-0007, ADR-0012)
- [X] T011 [P] Test `qualifies_for_write` truth table in `tests/boundary/test_qualify.py` (ADR-0012)
- [X] T012 [P] Add AST/import boundary test in `tests/boundary/test_patterns_boundary.py`: `confirm_patterns` imports nothing from `lab`, no logging or client-specific modules (ADR-0008, ADR-0013)
- [X] T013 [P] Implement Pydantic models in `src/lab/records.py` for `StagedObservation` and `RunRecord`, enforcing data-model.md `Staged observation.run_id`, `Staged observation.timestamp`, `Staged observation.protocol_version`, `Staged observation.transport`, `Staged observation.request_sent`, `Staged observation.action`, `Staged observation.content_valid`, `Staged observation.code_matched`, `Staged observation.elapsed_ms`, `Staged observation.rounds`, `Staged observation.model_capability_seen`, and `Run record.run_id`, `Run record.date`, `Run record.protocol_version`, `Run record.transport`, `Run record.source`, `Run record.ui_rendered`, `Run record.human_answered`, `Run record.fallback_skipped_person`, `Run record.derived_verdict`, `Run record.override_verdict`, `Run record.verdict`, `Run record.notes` (`not_testable` requires non-empty notes), matching contracts/run-record.schema.json (ADR-0006)
- [X] T014 Implement the append-only stores in `src/lab/records.py` (staging writer to gitignored `.lab-staging/observations.jsonl` and committed one-line-per-run writer to `results/runs/<client-slug>.jsonl`, each with advisory file lock, never rewriting) plus redaction of tokens and home paths before write (ADR-0006, ADR-0013) (depends on T013)
- [X] T015 [P] Test store and models in `tests/records/test_records.py`: schema validity, redaction, concurrent appends, rejection of `not_testable` without notes (ADR-0006)
- [X] T016 [P] Implement verdict derivation in `src/lab/verdict.py` per data-model.md "Verdict derivation" (requested decline counts as success; override recorded not rewritten) and test it in `tests/records/test_verdict.py` (ADR-0011)
- [X] T017 Build the low-level server skeleton in `src/lab/server/app.py`: tool registry from contracts/mcp-tools.md, per-call staged-observation writing helper to `.lab-staging/observations.jsonl`, protocol-version and declared-capability extraction (verified in T005) (ADR-0001, ADR-0003)
- [X] T018 [P] Implement stdio entry in `src/lab/server/stdio.py` and HTTP entry (Streamable HTTP at `/mcp`, fast `server/discover`) in `src/lab/server/http.py` (ADR-0003)
- [X] T019 Create the in-process test client fixture in `tests/server/conftest.py` that can declare/omit capabilities and select protocol version (ADR-0005)
- [X] T020 [P] Implement `lab` CLI skeleton in `src/lab/cli/__init__.py` with subcommands `next`, `matrix`, `check`, `serve`, `strategies` per contracts/cli.md (argparse, stubs) (ADR-0011)

**Checkpoint**: foundation ready; lint, mypy, pytest green.

---

## Phase 3: User Story 1 - Validate the server with the control client (P1) 🎯 MVP

**Goal**: Capability probe, E01, E04, F1, `submit_answer` on both protocol versions and both transports; clear result without capability.

**Independent Test**: automated tests complete E01, E04, F1 and the no-capability path on both versions; owner then validates with the Inspector control (done through US2).

### Tests for US1 (write first)

- [X] T021 [P] [US1] Test `probe_capabilities` records protocol, client info and raw capabilities in `tests/server/test_capabilities.py` (FR-006)
- [X] T022 [P] [US1] Test no-elicitation call returns plain result, logs `not_declared`, completes under 5 s, no hang, in `tests/server/test_not_declared.py` (FR-003, SC-006, ADR-0001)
- [X] T023 [P] [US1] Test E01 (`E01_code`, `E01_pure`) round trip on 2026-07-28 and on 2025-11-25 in `tests/server/test_e01.py` (ADR-0001, ADR-0003)
- [X] T024 [P] [US1] Test E04 (`E04_decline`, `E04_cancel`) outcomes and verdict expectations in `tests/server/test_e04.py` (ADR-0001, ADR-0011)
- [X] T025 [P] [US1] Test F1 with `submit_answer`, including that F1 never qualifies, in `tests/server/test_f1.py` (ADR-0007)
- [X] T026 [P] [US1] Test tampered/replayed `requestState` is rejected and a retry repeats no side effect in `tests/server/test_state_integrity.py` (FR-004, FR-005, ADR-0001)
- [X] T027 [P] [US1] Test both transports start and answer discovery in `tests/server/test_transports.py` (stdio via subprocess pipe, HTTP via in-process ASGI) (ADR-0003)

### Implementation for US1

- [X] T028 [US1] Implement `probe_capabilities` in `src/lab/server/probes_capabilities.py` (FR-006)
- [X] T029 [US1] Implement HMAC-signed `requestState` helper in `src/lab/server/state.py` (ephemeral key, case id, round number; format per T005) (ADR-0001)
- [X] T030 [US1] Implement E01 and E04 in `src/lab/server/probes_elicitation.py`: MRTR on 2026-07-28, legacy `elicitation/create` on 2025-11-25, random code via data-model.md `Staged observation.code_matched`, no-secret forms, missing boolean = "no", plain `not_declared` result when elicitation is absent (ADR-0001, ADR-0006)
- [X] T031 [US1] Implement F1 and `submit_answer` in `src/lab/server/probes_fallback.py` (ADR-0007)
- [X] T032 [US1] Wire tools into `src/lab/server/app.py` and make `lab serve --transport stdio|http` work (ADR-0003)

**Checkpoint**: US1 tests pass on both versions and transports.

---

## Phase 4: User Story 2 - Guided manual testing of one client (P1)

**Goal**: `lab next` per contracts/cli.md.

**Independent Test**: CLI logic tested with simulated observations (no client); owner then runs it against the Inspector.

### Tests for US2 (write first)

- [X] T033 [P] [US2] Test progress and resume (first sub-case without assessment, quit/restart, no duplicates) in `tests/cli/test_resume.py` (FR-014, SC-002, ADR-0011)
- [X] T034 [P] [US2] Test run matching by client name, sub-case and timestamp, ignoring older runs and other clients, in `tests/cli/test_matching.py` (FR-016, ADR-0011)
- [X] T035 [P] [US2] Test `x` and `h` records (null server fields, reason in data-model.md `Run record.notes`, `Run record.source`) in `tests/cli/test_x_h.py` (FR-018, ADR-0011)
- [X] T036 [P] [US2] Test verdict display and override with reason in `tests/cli/test_override.py` (FR-019)

### Implementation for US2

- [X] T037 [US2] Implement progress/resume computed from records (no state file) in `src/lab/cli/progress.py` (ADR-0011)
- [X] T038 [US2] Implement observation matching and waiting loop over `.lab-staging/observations.jsonl` in `src/lab/cli/waiter.py` with single-key `x`/`h` via `termios` (research R7, R9) (ADR-0011)
- [X] T039 [US2] Implement the prompt flow in `src/lab/cli/next.py`: print progress and exact paste prompt, start HTTP server when data-model.md `Case registry.needs_http`, ask the two yes/no questions plus note (and "did the client or model skip you?" for fallbacks), derive verdict, merge observation + assessment into one `RunRecord` line in `results/runs/<client-slug>.jsonl`, regenerate matrix, Enter/`q` (ADR-0011, ADR-0006)
- [X] T040 [US2] Prompt wording for E01, E04, F1 and the Inspector control in `src/lab/cases.py`, short and exact (ADR-0011)
- [X] T041 [P] [US2] Implement `lab serve` options (`--transport`, `--remote` stub that errors until US7) in `src/lab/cli/serve.py` (contracts/cli.md)

**Checkpoint**: CLI tests pass; ready for the owner's Inspector session.

---

## Phase 5: User Story 3 - Compatibility matrix from evidence (P1)

**Goal**: Deterministic `COMPATIBILITY.md`, `lab check`.

**Independent Test**: fixture run files produce an identical document each time; drift, schema and redaction checks work.

### Tests for US3

- [X] T042 [P] [US3] Test row key `(client, surface, transport, protocol_version)`, latest-run-wins, parent collapse with `partial`, run-ID links in `tests/matrix/test_matrix.py` (FR-023, FR-026, clarifications 1–2)
- [X] T043 [P] [US3] Test C01 and F5 render in a separate "never confirmation" group in `tests/matrix/test_columns.py` (FR-024, ADR-0012)
- [X] T044 [P] [US3] Test byte-identical regeneration and `lab check` drift detection in `tests/matrix/test_drift.py` (SC-004)
- [X] T045 [P] [US3] Test schema validation and redaction scan failures in `tests/records/test_check.py` (FR-025, ADR-0006, ADR-0013)

### Implementation for US3

- [X] T046 [US3] Implement generator in `src/lab/matrix.py` writing `COMPATIBILITY.md` with a "generated, do not edit" header; every non-`untested` cell links run IDs (ADR-0006, ADR-0012)
- [X] T047 [US3] Implement `lab matrix` and `lab check` (schema against contracts/run-record.schema.json, drift check, token and home-path scan) in `src/lab/cli/check.py` (ADR-0013)
- [X] T048 [US3] Extend `.github/workflows/ci.yml` with the evidence steps: `uv run lab check` (validate, drift, redaction) (ADR-0013)

**Checkpoint**: matrix regenerates from run files.

---

## Phase 6: M1 closing (documentation and owner stop)

- [X] T049 [P] Write `README.md` (setup, `wsl.exe` launch snippet, config snippet for the Inspector; state that automated tests say nothing about client compatibility) (FR-034, FR-044, ADR-0005)
- [X] T050 [P] Write `PROTOCOL.md` for the Inspector control session using `lab next`, including `x`, `h`, resume (ADR-0005, ADR-0011)
- [ ] T051 [OWNER] Run the Inspector control with `uv run lab next --client inspector`; verify `x`, `h`, resume after quit; judge whether the flow is light enough (ADR-0011)
- [ ] T052 **STOP**: report M1 results to the owner and wait for review before M2 (FR-046)

---

## Phase 7: User Story 4 - Complete elicitation case set (P2, M2)

**Goal**: E02, E03, E05–E08.

**Independent Test**: each case has a server test; delays and rounds measured.

### Tests for US4

- [ ] T053 [P] [US4] Test E02 field types (string, integer, number, boolean, single-select, multi-select) in `tests/server/test_e02.py`
- [ ] T054 [P] [US4] Test E03 defaults, optional fields, cleared default, unticked checkbox = "no" in `tests/server/test_e03.py` (FR-010)
- [ ] T055 [P] [US4] Test E05 delayed answers use an injectable clock (no real 240 s wait) and record data-model.md `Staged observation.elapsed_ms` in `tests/server/test_e05.py`
- [ ] T056 [P] [US4] Test E06 two rounds with validated state per round, tamper rejected, in `tests/server/test_e06.py` (ADR-0001)
- [ ] T057 [P] [US4] Test E07 URL mode and E08 (E01 under auto-approve) in `tests/server/test_e07_e08.py`
- [ ] T058 [P] [US4] Test no form ever contains a secret-typed or secret-named field in `tests/server/test_no_secrets.py` (FR-010, ADR-0006)

### Implementation for US4

- [ ] T059 [US4] Implement E02, E03 in `src/lab/server/probes_elicitation.py`
- [ ] T060 [US4] Implement E05 with sub-cases `E05_10s/80s/100s/240s` and injectable clock in `src/lab/server/probes_elicitation.py`
- [ ] T061 [US4] Implement E06, E07, E08 in `src/lab/server/probes_elicitation.py`
- [ ] T062 [US4] Add prompts and expected outcomes for new cases in `src/lab/cases.py`; extend `PROTOCOL.md` (FR-035)

---

## Phase 8: User Story 5 - Fallback patterns and model request (P2, M2)

**Goal**: F2–F5, `commit`, C01, F3 page.

**Independent Test**: each pattern has a server test; the page proves one-time use and expiry.

### Tests for US5

- [ ] T063 [P] [US5] Test C01 not declared → `not_declared` and no request sent; declared → capability recorded as sent, structure-only check, untrusted answer, in `tests/server/test_c01.py` (ADR-0012)
- [ ] T064 [P] [US5] Test F2 preview/token/`commit` idempotent per token in `tests/server/test_f2.py` (ADR-0007, ADR-0001)
- [ ] T065 [P] [US5] Test F3 link accepted once, then refused, and refused after expiry, plus two-step `commit` verification in `tests/server/test_f3.py` (ADR-0007, clarification 3)
- [ ] T066 [P] [US5] Test `commit` carries `destructiveHint` (F4) and F5 returns instructions with no protocol request in `tests/server/test_f4_f5.py` (ADR-0007, ADR-0012)
- [ ] T067 [P] [US5] Test that no code path or test sends `sampling/createMessage` (grep-style AST test) in `tests/boundary/test_no_sampling.py` (ADR-0012)

### Implementation for US5

- [ ] T068 [US5] Implement C01 in `src/lab/server/probes_model_request.py` with an initially empty capability-name mapping table recorded in `src/lab/server/capability_map.py`, capturing raw declarations in data-model.md `Staged observation.model_capability_seen` (ADR-0012)
- [ ] T069 [US5] Implement F2, F4, F5 and `commit` in `src/lab/server/probes_fallback.py` (ADR-0007, ADR-0012)
- [ ] T070 [US5] Implement F3 page and link store in `src/lab/server/page.py` (`/confirm/<token>`, enforcing data-model.md `F3 confirmation link.used` for single use and `F3 confirmation link.expires_at` for expiry, loopback listener when running over stdio, configurable link host) (ADR-0007)
- [ ] T071 [US5] Add prompts, expected outcomes and the F4 approval-settings question in `src/lab/cases.py` and `src/lab/cli/next.py` (ADR-0006, ADR-0007)
- [ ] T072 [US5] Extend `PROTOCOL.md` for fallbacks and C01; add the F3 alternative-flow notes (synchronous wait, one-way click) as documented-but-unbuilt sub-cases for use only if two-step fails (FR-009)

**Checkpoint (M2 exit)**: every case and pattern has a server test; page accepts each link once.

---

## Phase 9: User Story 6 - Run the real client queue (P2, M3–M5)

**Goal**: Logged runs and verdicts per client in ADR-0009 order. Agent role: prepare config snippets and fix harness problems; **never operate clients**.

**Independent Test**: per client, the owner's ~10-minute script ends with a verdict per case (`untested` allowed with a reason).

- [ ] T073 [P] [US6] Write per-client config snippets and manual script sections in `README.md` and `PROTOCOL.md` for Claude Code, VS Code (GitHub Copilot), Open WebUI, Claude Desktop (local stdio and remote HTTP), Claude.ai (remote HTTP), LibreChat, Antigravity (CLI, app, IDE), and OpenClaw (default, MCP Apps enabled) (FR-035, ADR-0009)
- [ ] T074 [US6] Add client/surface presets (names, surface, transport, needs HTTP) in `src/lab/cli/clients.py` so `lab next --client <name>` needs no manual fields (ADR-0009, ADR-0011)
- [ ] T075 [OWNER] [US6] M3: run Claude Code (all surfaces) then VS Code with `lab next`; log runs and verdicts (ADR-0009)
- [ ] T076 [US6] Triage harness problems found in M3 and fix them with tests before M4 (spec US6 scenario 3)
- [ ] T077 [OWNER] [US6] M4: run Open WebUI, Claude Desktop (local stdio, plus remote HTTP after US7 gate), Claude.ai (after US7 gate), and LibreChat on a recent build with `protocol: auto` (ADR-0003, ADR-0009)
- [ ] T078 [OWNER] [US6] M5: run Antigravity (CLI, then app and IDE) and OpenClaw (default and MCP Apps enabled); record a fallback result for every failing case (ADR-0007)
- [ ] T079 [US6] Map observed model-completion capability names into `src/lab/server/capability_map.py` from recorded runs and update C01 tests (ADR-0012)
- [ ] T080 [US6] Regenerate `COMPATIBILITY.md`, run `lab check`, and confirm every mandatory client has a verdict or a reasoned `untested`/`not_testable` (SC-007)

---

## Phase 10: User Story 7 - Safe remote exposure (P3, M4 gate)

**Goal**: Authenticated, probe-only remote mode; tunnel closed after each session.

**Independent Test**: unauthenticated request refused; non-probe capability absent; address dead after session.

- [ ] T081 [P] [US7] Test missing/invalid bearer token refused on `/mcp` and `/confirm/*`; remote tool list is probe-only in `tests/server/test_remote_auth.py` (ADR-0010)
- [ ] T082 [US7] Implement bearer auth middleware and per-session random token (never written to results or git) in `src/lab/server/auth.py`; make `lab serve --remote` enforce it and expose probe tools only (ADR-0010)
- [ ] T083 [US7] Verify which authentication methods Claude.ai and Claude Desktop accept for remote connectors; record in research.md R10 (ADR-0010)
- [ ] T084 [US7] Based on T083: if Claude.ai / Claude Desktop accept static bearer, skip OAuth and test with bearer; if OAuth 2.1 is required, add a minimal local OAuth flow in `src/lab/server/auth.py` with tests; if neither method is supported, log `not_testable` with reason (ADR-0010, clarification 4)
- [ ] T085 [US7] Make `lab next` remind the owner to close the tunnel at session end and record the confirmation in data-model.md `Run record.notes` (ADR-0010, SC-012)
- [ ] T086 [OWNER] [US7] Open the tunnel for each Claude.ai and Claude Desktop remote connector session and close it afterwards; confirm the address no longer answers (ADR-0010)

---

## Phase 11: User Story 8 - Messaging delivery (P3, M6)

**Goal**: Telegram and WhatsApp round trips by native elicitation, text relay (F1), link (F3), owner-only answers.

**Independent Test**: one logged run and verdict per app and method; another sender is rejected.

- [ ] T087 [P] [US8] Test sender-identity gate in `tests/server/test_sender_identity.py`: an answer carrying a sender id other than the configured owner id is not accepted as confirmation (FR-039, ADR-0010)
- [ ] T088 [US8] Implement the optional sender-identity check on F1 `submit_answer` and the F3 page in `src/lab/server/identity.py` with owner id from an environment variable that is never recorded (ADR-0010)
- [ ] T089 [US8] Add messaging presets (`openclaw-telegram`, `openclaw-whatsapp`) and prompts to `src/lab/cli/clients.py` and `PROTOCOL.md`; add a configurable phone-reachable link host for F3 (ADR-0007)
- [ ] T090 [OWNER] [US8] Run each app × method (native, F1, F3); log `not_testable` with a reason when no phone-reachable URL exists (FR-040, ADR-0010)

---

## Phase 12: User Story 9 - Reusable confirmation patterns (P3, M7)

**Goal**: Documented strategy per client and a Dayo recommendation from evidence.

**Independent Test**: module imports alone; every mandatory client has a path or explicit refusal; each recommendation cites run IDs.

- [ ] T091 [P] [US9] Test `choose` never returns a non-qualifying method and returns `None` (refuse) when none qualify, in `tests/boundary/test_choose.py` (FR-027, ADR-0012)
- [ ] T092 [P] [US9] Test strategy data validation (non-empty `evidence_run_ids`, every mandatory client present) in `tests/boundary/test_strategies.py` (FR-043)
- [ ] T093 [US9] Implement `ClientStrategy` and `choose` in `src/confirm_patterns/strategy.py` per contracts/patterns-api.md, enforcing data-model.md `Confirmation strategy.evidence_run_ids` (ADR-0008)
- [ ] T094 [US9] Add a script `src/lab/cli/strategies.py` (`lab strategies`) that drafts strategy data from `COMPATIBILITY.md` records; owner approves before it is committed (ADR-0008, MILESTONES M7)
- [ ] T095 [US9] Write `docs/PATTERNS.md`: module interface, per-client first choice, fallback, refusal condition, and a Dayo recommendation, each citing run IDs (FR-043, ADR-0007, ADR-0012)
- [ ] T096 [OWNER] [US9] Review and approve the strategy data and recommendation (MILESTONES M7)

---

## Phase 13: Polish & Cross-Cutting

- [ ] T097 [P] Full-suite timing check under 60 s; fix slow tests (SC-005)
- [ ] T098 [P] Terminology audit: every document uses elicitation, model request and instructed action consistently; no wording that counts C01/F5/F1 as confirmation (FR-027, FR-031, SC-008)
- [ ] T099 [P] Grep committed results for tokens and home paths; run `uv run lab check` (SC-009)
- [ ] T100 Run quickstart.md scenarios 1–5 and record results (agent-runnable only)
- [ ] T101 Ask the owner to fix `docs/adr/README.md` (stale 0012 status, missing 0013 row); do not edit it
- [ ] T102 Release/publish workflow only if the owner requests it after M7 (ADR-0013 defers it)

---

## Dependencies & Execution Order

- Setup → Foundational → US1 → US2 → US3 (US2 needs US1's server and records; US3 needs records) → closing docs → **owner stop** → US4/US5 (parallel) → US6 (needs US4/US5 and, for Claude.ai and Claude Desktop remote connectors, US7) → US8 (needs OpenClaw verdicts from US6) → US9 (needs evidence from US6/US8) → Polish.
- US7 can start after Foundational but must finish before Claude.ai and Claude Desktop remote testing in US6.
- Within each story: tests first, then models, services, endpoints.

## Parallel Examples

- Foundational: T009, T010, T011, T012, T013, T018, T020 in parallel.
- US1 tests T021–T027 in parallel; US3 tests T042–T045 in parallel.
- US4 tests T053–T058 and US5 tests T063–T067 in parallel across stories.

## Implementation Strategy

- **MVP**: Setup + Foundational + US1 + US2 + US3 (M1), then the owner stop.
- Incremental: M2 (US4, US5) → owner-run clients (US6, US7) → messaging (US8) → patterns (US9).
- Any step whose verification (T005) shows the low-level SDK cannot express a case halts for owner decision (ADR-0004 "revisit when").

## Notes

- Tasks marked [OWNER] are never executed by the agent.
- ADRs are never edited; conflicts stop the work and go to the owner (constitution I).


---

## Phase 14: Convergence

- [X] T103 Scan decoded JSON string values (not only raw escaped lines) in `src/lab/cli/check.py` and handle JSON-escaped backslashes in `src/lab/records.py` so `lab check` catches unredacted Windows (`C:\Users\...`) and WSL UNC (`\\wsl.localhost\...\home\...`) paths in committed JSONL files, with regression tests in `tests/records/test_check.py`, per FR-025 / SC-009 / Constitution V (partial)
- [X] T104 Handle missing (`"unknown"`) or unrecognized `clientInfo.name` in `src/lab/cli/waiter.py` and `src/lab/cli/next.py` by prompting a one-line owner confirmation when `case_id` and `timestamp >= since` match (instead of silently deadlocking), with tests in `tests/cli/test_matching.py`, per FR-016 / US2/AC2 / research.md R7 (partial)
- [X] T105 Extend `tests/server/test_transports.py` to test full tool calls over Streamable HTTP on both `2026-07-28` and `2025-11-25` (verifying `transport="http"` in staged observations), and add loopback CORS support in `src/lab/server/http.py` so browser clients like MCP Inspector direct mode succeed on `OPTIONS /mcp`, per FR-001 / US1/AC4 (partial)
- [X] T106 Record failure `StagedObservation` entries for unknown tool calls in `src/lab/server/app.py`, unknown `case_id` in `src/lab/server/probes_elicitation.py`, and invalid `submit_answer` calls in `src/lab/server/probes_fallback.py` (while keeping replayed `requestState` side-effect-free per FR-005), with tests, per contracts/mcp-tools.md (partial)
