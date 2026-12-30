# Feature Specification: Elicitation Compatibility Lab

**Feature Branch**: `001-elicitation-compat-lab`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Build mcp-elicitation-compat-lab: a small MCP server and manual test procedure that shows how real AI clients (Claude Code, VS Code with GitHub Copilot, Open WebUI, Claude chat, LibreChat, Antigravity, OpenClaw) behave when a tool needs input from the person in the middle of a call. The results decide how Dayo Notes Writer confirms file paths and names before writing, and the lab leaves reusable confirmation patterns. The owner runs every client test by hand; one guided command resumes, shows the prompt to paste, records what happened and regenerates a compatibility matrix. Every result is a versioned, reproducible record. Covers the whole project (server, tests, manual runs, messaging delivery, generalized patterns). Only a person's answer counts as confirmation for file writes; model answers and instructed actions are tested but never count. Old sampling is not tested."

**Governing decisions**: Accepted ADRs 0001, 0003–0013 (ADR-0002 is superseded by ADR-0012 and ignored). Each requirement below cites the ADR behind it. Constitution v2.0.1 applies.

## Vocabulary *(used identically everywhere, ADR-0012)*

- **Elicitation**: the server asks the **person** through the client. Cases E01–E08. Primary subject (ADR-0001).
- **Model request**: the server asks the client to run one model completion and return text. Case C01. The answer is untrusted and is never human confirmation (ADR-0012).
- **Instructed action**: the tool result tells the model to answer or act, with no protocol request. Fallback F5. Never human confirmation (ADR-0012, ADR-0007).
- **Fallback patterns**: F1 model-relayed question, F2 preview then commit, F3 confirmation link, F4 client approval prompt on a destructive-annotated commit, F5 instructed action (ADR-0007, ADR-0012).
- **Owner**: the one person who runs all client tests by hand (ADR-0005).
- **Run record**: one versioned line of evidence for one case in one client (ADR-0006).

## Clarifications

### Session 2026-12-30

- Q: Should multi-variant test cases—E01 (code-check vs. pure-confirmation), E04 (decline vs. cancel), and E05 (10s, 80s, 100s, and 240s delays)—be tracked as separate sub-case IDs or grouped under their parent case ID? → A: Separate sub-case IDs in run records and `lab next` (e.g., `E01_code`, `E01_pure`, `E04_decline`, `E04_cancel`, `E05_10s`, `E05_80s`, `E05_100s`, `E05_240s`), collapsed into one parent column (`E01`, `E04`, `E05`) in `COMPATIBILITY.md` with `partial` when some variants pass and others fail.
- Q: When a client is tested across multiple surfaces, transports, protocol versions, or re-run after an update, how should `COMPATIBILITY.md` group rows and resolve multiple runs for the same cell? → A: One row per `(client, surface, transport, protocol_version)` combination; if the same combination is re-run, the latest run sets the cell verdict while older runs remain in JSONL history.
- Q: When fallback pattern F3 sends a confirmation link to the lab's web page, how should the tool call complete once the person clicks the link? → A: Asynchronous two-step by default (`probe_fallback("F3")` returns the one-time link immediately, and a follow-up `commit` verifies the recorded click); because this also probes client behavior, if the two-step flow fails in practice the lab must experiment with alternatives (e.g., synchronous wait or one-way click).
- Q: Which authentication method should the HTTP server implement for remote exposure (such as testing Claude.ai and Claude Desktop remote connectors over a temporary HTTPS tunnel)? → A: Static Bearer token by default, plus a minimal local OAuth 2.1 flow added in M4 if Claude.ai or Claude Desktop requires it for remote MCP connectors.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Validate the server with the control client (Priority: P1)

The owner starts the lab, connects a neutral control client (MCP Inspector, not ranked) and gets a trustworthy baseline before any real client is blamed for anything. Covers capability discovery, E01 (one confirmation), E04 (decline and cancel) and F1 (model-relayed question), on both protocol versions and both transports.

**Why this priority**: Every later verdict depends on knowing the server itself behaves correctly (ADR-0004, ADR-0003). This is manifest Phase 1 / milestone M1 and the first stop for owner review.

**Independent Test**: Automated server tests complete E01, E04 and F1 with an in-process client on both protocol versions; the owner then walks the Inspector control through the guided command. Delivers a validated server and the first matrix.

**Acceptance Scenarios**:

1. **Given** a client that declares no elicitation capability, **When** it calls an elicitation probe, **Then** the server asks nothing, returns a plain result saying so, logs `not_declared`, and does not hang or crash (ADR-0001).
2. **Given** a client on protocol 2026-07-28, **When** it calls E01, **Then** the server returns an input-required result, the client repeats the call with the answer, and the final result reports the person's answer (ADR-0001).
3. **Given** a client on protocol 2025-11-25, **When** it calls E01, **Then** the server uses the older server-initiated request and the outcome is recorded as a compatibility check (ADR-0001, ADR-0003).
4. **Given** the same server, **When** it is reached over stdio and over HTTP, **Then** both transports work for both protocol versions and every record states which was used (ADR-0003).
5. **Given** a retried call after an input-required result, **When** the call is repeated with the same state, **Then** no side effect is repeated (ADR-0001).

---

### User Story 2 - Guided manual testing of one client (Priority: P1)

The owner runs one command per session, left open in a terminal. It resumes at the first case or pattern with no recorded result, shows progress, starts the HTTP server when the client needs it, prints the exact prompt to paste into the client, waits for the matching run, shows the outcome, asks whether the person saw the request and answered it themselves (plus an optional note), saves, regenerates the matrix, and offers the next case. While waiting, one key records "nothing reached the server" (with a reason) and another records a client hang. The owner never types a run ID or edits JSON.

**Why this priority**: The owner runs every client test by hand; if recording is slow, results get skipped (ADR-0011, ADR-0005). This is the project's main usability promise.

**Independent Test**: Using the control client, the owner runs the command, completes several cases, quits mid-session, restarts, and confirms it resumes at the right case; `x` and `h` each produce a record.

**Acceptance Scenarios**:

1. **Given** a client with some cases recorded, **When** the owner starts the command for that client, **Then** it shows progress and resumes at the first unrecorded case (ADR-0011).
2. **Given** a prompt is shown and the owner pastes it into the client, **When** the matching run reaches the server (including from a server the client itself started over stdio), **Then** the command detects it, ignores older runs, and shows the outcome (ADR-0011).
3. **Given** the outcome is shown, **When** the owner answers the two yes/no questions, **Then** the record is saved, the matrix is regenerated, and Enter continues to the next case while `q` quits (ADR-0011).
4. **Given** the client never contacts the server, **When** the owner presses `x` and gives a reason, **Then** a record is saved with empty server-derived fields and the reason in the notes; `h` does the same for a hang (ADR-0011).
5. **Given** a recorded outcome, **When** the command derives the verdict, **Then** it compares the record with the case's expected outcome (a requested decline counts as success) and lets the owner override it (ADR-0011).
6. **Given** the owner quits and restarts, **When** the command resumes, **Then** nothing is lost and no case is repeated unless asked (ADR-0011).

---

### User Story 3 - Compatibility matrix from evidence (Priority: P1)

The owner opens a generated compatibility document showing clients against cases, where every cell is a verdict that traces to one or more run records. Model-request (C01) and instructed-action (F5) results appear in columns separate from elicitation cases so a reader cannot mistake a model's answer for a person's.

**Why this priority**: The matrix is the project's deliverable and the basis of the Dayo decision (ADR-0006, ADR-0012).

**Independent Test**: Given a set of run files, regenerating produces the same document byte for byte; deleting a run changes only the affected cell.

**Acceptance Scenarios**:

1. **Given** run files, **When** the matrix is regenerated, **Then** every cell shows one of `works`, `partial`, `declared_but_broken`, `not_declared`, `not_testable`, `untested` and links to its run IDs (ADR-0006).
2. **Given** a `not_testable` verdict without a reason, **When** validation runs, **Then** it is rejected (ADR-0006).
3. **Given** a run record containing a token or home path, **When** the pre-commit check runs, **Then** it is flagged for redaction (ADR-0006).
4. **Given** any hand edit to the matrix, **When** it is regenerated, **Then** the edit is gone (ADR-0006).
5. **Given** C01 and F5 results, **When** the matrix is rendered, **Then** they are in separate columns from E cases and marked "never confirmation" (ADR-0012).

---

### User Story 4 - Complete elicitation case set (Priority: P2)

The owner can test every elicitation case: E02 (string, integer, number, boolean, single-select, multi-select), E03 (defaults, optional fields, cleared default, unticked checkbox), E05 (answer after about 10, 80, 100 and 240 seconds), E06 (two sequential rounds in one call), E07 (URL mode) and E08 (E01 under auto-approve or autopilot). A random short code typed back by the person is evidence that a person saw the request; a pure-confirmation variant without it is also run.

**Why this priority**: Single confirmations (US1) are not enough to choose a Dayo strategy; real prompts have fields, delays and multiple rounds (manifest §7).

**Independent Test**: Every case has an automated server test using an in-process client; manual runs are separate.

**Acceptance Scenarios**:

1. **Given** a form with a code field, **When** the person types the correct code, **Then** the run records `code_matched` true as evidence a person saw it; an unchecked or missing boolean is treated as "no" (manifest §7, ADR-0006).
2. **Given** the delayed cases, **When** the person answers at each delay, **Then** the record includes elapsed time so timeouts show up as failures.
3. **Given** two sequential rounds, **When** both are answered, **Then** the result reflects both and state carried between rounds is validated as untrusted (ADR-0001).
4. **Given** any form, **When** it is built, **Then** it never asks for a secret (ADR-0006, ADR-0004).

---

### User Story 5 - Fallback patterns and model request (Priority: P2)

For clients where elicitation fails, the owner can test F1–F5 and C01. For every run the owner records whether the client or model skipped the person. F2 `commit`, F3 confirmation page (each link accepted once, then expired) and F4 destructive annotation are included, along with C01 (the server asks for one model completion, checks the answer's structure only, retries and reports) and F5.

**Why this priority**: Fallbacks are equally required (ADR-0007) and decide what Dayo does where elicitation fails; but they build on the control from US1.

**Independent Test**: Each pattern has an automated server test; the page test proves one-time use and expiry.

**Acceptance Scenarios**:

1. **Given** a client that does not declare a model-completion capability, **When** C01 is called, **Then** no model request is sent and the result is `not_declared` (ADR-0012).
2. **Given** a client that does declare one, **When** C01 runs, **Then** the exact capability the client sent is recorded without assuming its name, and the answer's structure is checked (ADR-0012).
3. **Given** F3, **When** a link is used a second time or after expiry, **Then** the page refuses it (ADR-0007).
4. **Given** F1, F5 or C01 results, **When** the lab reports on file-write confirmation, **Then** they never qualify; F2 qualifies only where the client forces approval of `commit`; F4 is recorded with the client's approval settings (ADR-0007, ADR-0012).

---

### User Story 6 - Run the real client queue (Priority: P2)

The owner works through clients in queue order, lowest to highest expected failure: Claude Code, VS Code (GitHub Copilot), Open WebUI, Claude Desktop (local stdio and remote HTTP), Claude.ai (remote HTTP), LibreChat, Antigravity (CLI, then app and IDE), OpenClaw (default settings and with MCP Apps enabled). The Inspector is the control. Claude Desktop and Claude.ai are tested as separate clients; Claude Desktop also gets a local stdio probe, since documentation does not promise forms in chat. Each client gets a configuration snippet and a short manual script of about 10 minutes.

**Why this priority**: This is the evidence-gathering core, but it needs US1–US5 first (ADR-0005, ADR-0009).

**Independent Test**: Per client, the owner follows the manual script and ends with logged runs and a verdict per case (`untested` allowed with a reason).

**Acceptance Scenarios**:

1. **Given** each client, **When** it connects, **Then** the capability probe records protocol version, client name and version, and declared capabilities (research questions 1–6, manifest §3).
2. **Given** an HTTP-only or remote client (Open WebUI, Claude Desktop remote connector, Claude.ai, LibreChat), **When** the owner runs it, **Then** the server is reached over HTTP and the record shows transport and protocol (ADR-0003).
3. **Given** a harness problem found in the first two clients, **When** the owner moves on, **Then** the problem is fixed before the HTTP and remote clients start (M3 exit).
4. **Given** every run, **When** it is recorded, **Then** it carries client, version, surface, OS, model, transport, protocol, declared capabilities, date and whether a human answered (ADR-0006).

---

### User Story 7 - Safe remote exposure (Priority: P3)

For Claude.ai and Claude Desktop remote connectors, which need a public HTTPS address, the owner exposes the server with authentication, with only probe tools reachable, and closes the tunnel after each session. The server has no access to the vault or personal files.

**Why this priority**: Required to test Claude.ai and Claude Desktop remote connectors, but a security gate rather than new behavior (ADR-0010).

**Independent Test**: With the tunnel open, an unauthenticated request is refused and non-probe capabilities are absent; after the session the address no longer answers.

**Acceptance Scenarios**:

1. **Given** the remote endpoint, **When** a request lacks valid credentials, **Then** it is refused (ADR-0010).
2. **Given** a client that cannot use a supported authentication method, **When** the owner records it, **Then** the verdict is `not_testable` with a reason, and no open endpoint is used (ADR-0010).
3. **Given** a finished session, **When** the owner closes it, **Then** the tunnel is closed and the guided command reminds the owner to do so (ADR-0010).

---

### User Story 8 - Messaging delivery (Priority: P3)

The owner tests whether a question and its answer make the round trip through Telegram and WhatsApp (starting through OpenClaw) by three methods: native elicitation, text relay (F1) and link (F3, which needs a URL the phone can reach). Only the owner's sender identity may answer.

**Why this priority**: Extends the findings to chat platforms beyond IDEs but depends on the OpenClaw result (ADR-0007, ADR-0010).

**Independent Test**: For each app and method, one logged run and a verdict; an answer from another sender is rejected.

**Acceptance Scenarios**:

1. **Given** each app and method, **When** tested, **Then** it receives a verdict.
2. **Given** an answer from a sender other than the owner, **When** it arrives, **Then** it is not accepted as confirmation (ADR-0010).
3. **Given** no phone-reachable URL, **When** F3 is tested, **Then** it is logged `not_testable` with the reason (M6).

---

### User Story 9 - Reusable confirmation patterns for Dayo (Priority: P3)

A reader (the Dayo Notes Writer maintainer) gets a documented confirmation strategy per client: what to try first, what to fall back to, and when to refuse the write. The confirmation logic lives in a separate module that depends on no probe, logging or client-specific code. Client differences are data or a strategy order drawn from the matrix. Every recommendation points to run IDs.

**Why this priority**: It is the project's final goal, but it can only be written from the evidence (ADR-0008, ADR-0007, ADR-0012).

**Independent Test**: The module is imported by itself in a test with no lab code present; a review checks that every mandatory client has a path or an explicit refusal and every recommendation cites run IDs.

**Acceptance Scenarios**:

1. **Given** a client, **When** the strategy is looked up, **Then** it gives a first choice, a fallback and a refusal condition.
2. **Given** a client where only model-answerable patterns work (F1, F5, C01), **When** a file write is requested, **Then** the strategy refuses the write, because only a person's answer counts (ADR-0012).
3. **Given** the module's interface, **When** Dayo's maintainer reads the documentation, **Then** they can integrate without the lab (ADR-0008).

---

### Edge Cases

- Client declares elicitation but returns instant cancel, empty content, or a missing property: recorded as `declared_but_broken` or `partial`, never silently `works`.
- Client hangs: owner records with `h`; no server-side timeout is faked into success.
- A client starts the stdio server itself, so its runs arrive without the guided command running: the command still matches the run to the current client and case (ADR-0011).
- Two clients or two sessions produce runs close together: older runs and runs from other clients are ignored by matching (ADR-0011).
- A person answers after a long delay (up to ~240 s): a late answer is recorded, not discarded, and timeouts are reported as such.
- A model answers a fallback on its own: `human_answered` false, the pattern does not qualify for writes (ADR-0006, ADR-0007).
- A model answers C01-type or F5 prompts with malformed text: the structure check fails and this is recorded; the content is never trusted (ADR-0012).
- Client sends state back altered between rounds: rejected as untrusted input (ADR-0001).
- F3 two-step flow fails due to client behavior (e.g., client refuses or drops the follow-up `commit` after link click): record the failure and experiment with alternative F3 completion flows (synchronous wait or one-way page completion).
- Combinations not run (protocol × transport × approval mode): left `untested`, never inferred (ADR-0003).
- A run record or log contains a token or home path: blocked at pre-commit (ADR-0006).
- The documentation of the spec or SDK changes the replacement for sampling: ADR-0012 is revisited, not worked around.

## Requirements *(mandatory)*

### Functional Requirements

**Server and protocol**

- **FR-001**: The system MUST serve protocol versions 2026-07-28 and 2025-11-25 over both stdio and Streamable HTTP, and answer discovery quickly (ADR-0003).
- **FR-002**: The system MUST deliver elicitation on 2026-07-28 through the input-required retry mechanism and keep the older server-initiated path as a compatibility check (ADR-0001).
- **FR-003**: The system MUST NOT ask when the client does not declare elicitation; it MUST return a plain result stating so and log `not_declared` (ADR-0001).
- **FR-004**: The system MUST treat state returned by the client between rounds as untrusted and validate it (ADR-0001).
- **FR-005**: A retried call MUST NOT repeat a side effect (ADR-0001).
- **FR-006**: The system MUST expose a capability probe that returns and logs protocol version, client name and version, and declared capabilities (manifest §6).
- **FR-007**: The system MUST implement elicitation cases E01–E08, each testable on its own; multi-variant cases MUST be tracked as distinct sub-case IDs in run records and `lab next` (`E01_code`, `E01_pure`, `E04_decline`, `E04_cancel`, `E05_10s`, `E05_80s`, `E05_100s`, `E05_240s`) (manifest §7, ADR-0001, ADR-0011).
- **FR-008**: The system MUST implement model request case C01; it MUST send the request only if the client declares a model-completion capability, MUST record the capability exactly as sent without assuming its name, MUST check only the structure of the answer, and MUST otherwise return `not_declared` (ADR-0012).
- **FR-009**: The system MUST implement fallbacks F1–F5, including a preview/commit pair, a one-time confirmation page for F3 that accepts each link once and expires it, and a destructive-annotated commit (ADR-0007, ADR-0012). By default, F3 MUST use an asynchronous two-step flow (return the one-time link immediately, then verify the server-recorded click on a follow-up `commit`); if real client testing shows this flow fails due to client behavior, the lab MUST experiment with alternative F3 completion flows (such as synchronous wait or one-way page completion) and record the findings.
- **FR-010**: Forms MUST NOT request secrets; an unchecked or missing boolean MUST be treated as "no" (manifest §7, ADR-0006).
- **FR-011**: The system MUST be deterministic: no model API calls, no third-party services, no database, no plugin system, no dashboard (ADR-0004).
- **FR-012**: The system MUST run on Linux/WSL, including when launched from Windows-side clients through `wsl.exe` (ADR-0004).
- **FR-013**: Elicitation cases MUST show a random short code the person types back, with a pure-confirmation variant also available (ADR-0006).

**Guided testing and evidence**

- **FR-014**: A single guided command per client MUST resume at the first case or pattern without a recorded result, show progress, and offer the next case on Enter or quit on `q` (ADR-0011).
- **FR-015**: The guided command MUST start the HTTP server when the client needs it and MUST print the exact prompt to paste (ADR-0011).
- **FR-016**: The guided command MUST match a run to the current client and case, including runs written by a server the client started, and MUST ignore older runs (ADR-0011).
- **FR-017**: After a run arrives, the command MUST ask whether the person saw the request and whether they answered it themselves, accept an optional note, save, and regenerate the matrix (ADR-0011).
- **FR-018**: While waiting, `x` MUST record that nothing reached the server (with a reason) and `h` MUST record a client hang; these records have empty server fields and the reason in notes (ADR-0011).
- **FR-019**: The command MUST derive the verdict from the record and the case's expected outcome (a requested decline counts as success) and MUST let the owner override it (ADR-0011).
- **FR-020**: The tester MUST NOT need to type a run ID or edit JSON at any point (ADR-0011).
- **FR-021**: Every run MUST be stored as one line of structured data with: run ID, date, case, client, client version, surface, OS, model, transport, protocol version, declared capabilities, request sent, UI rendered, action, content valid, code matched, human answered, elapsed time, error, verdict, notes (ADR-0006, manifest §10).
- **FR-022**: Verdicts MUST be one of `works`, `partial`, `declared_but_broken`, `not_declared`, `not_testable`, `untested`; `not_testable` MUST include a reason in notes (ADR-0006).
- **FR-023**: The compatibility matrix MUST be generated from run files only, MUST NOT be edited by hand, and MUST be reproducible from them; it MUST render one row per `(client, surface, transport, protocol_version)` combination where the latest run for each sub-case sets the verdict (older runs remain in history), and multi-variant sub-cases MUST collapse into their parent column (`E01`, `E04`, `E05`), showing `partial` if some variants pass and others fail, and linking to all contributing run IDs (ADR-0003, ADR-0006).
- **FR-024**: The matrix MUST show C01 and F5 in columns separate from E cases (ADR-0012).
- **FR-025**: The system MUST redact tokens and home paths before commit and MUST flag any that remain (ADR-0006).
- **FR-026**: A run's verdict MUST trace back to its run ID(s); a verdict with no run is `untested` (ADR-0006).

**Confirmation rules**

- **FR-027**: Only a person's answer MUST count as confirmation for file writes; elicitation answers qualify, while C01, F5 and F1 results MUST NOT (ADR-0007, ADR-0012).
- **FR-028**: F2 MUST qualify only where the client forces approval of `commit`; F3 only where the model has no browser or HTTP tool; F4 MUST record the client's approval settings (ADR-0007).
- **FR-029**: For every fallback run the owner MUST record whether the client or model skipped the person (ADR-0006, ADR-0007).
- **FR-030**: Old sampling (`sampling/createMessage`) and anything depending on it MUST NOT be tested (ADR-0012).
- **FR-031**: Every document and result MUST use the three terms elicitation, model request and instructed action in the same way (ADR-0012).

**Testing boundary**

- **FR-032**: Automated tests MUST cover only the server through an in-process client; the coding agent MUST NOT launch, drive or automate any IDE or chat app (ADR-0005).
- **FR-033**: Automated tests MUST cover every case and pattern, including E01, E04 and F1 first, and a missing capability MUST end in a clear result, never a crash or hang (ADR-0005, ADR-0001).
- **FR-034**: Documentation MUST state that passing automated tests says nothing about client compatibility (ADR-0005).
- **FR-035**: A short manual script MUST exist, about 10 minutes per client, plus a configuration snippet per client (ADR-0005).
- **FR-036**: The queue order MUST be Claude Code, VS Code, Open WebUI, Claude Desktop, Claude.ai, LibreChat, Antigravity, OpenClaw, with the Inspector as an unranked control (ADR-0009).

**Remote exposure and messaging**

- **FR-037**: Remote exposure MUST require authentication (static Bearer token by default, with a minimal local OAuth 2.1 flow added in M4 if Claude.ai or Claude Desktop requires it for remote MCP connectors), MUST expose probe tools only, MUST have no access to the vault or personal files, and the tunnel MUST be closed after each session (ADR-0010).
- **FR-038**: A client that cannot authenticate with a supported method MUST be logged `not_testable` and not tested on an open endpoint (ADR-0010).
- **FR-039**: Messaging delivery MUST be tested for Telegram and WhatsApp by native elicitation, text relay (F1) and link (F3), and MUST accept answers only from the owner's sender identity (ADR-0007, ADR-0010).
- **FR-040**: F3 over messaging that has no phone-reachable URL MUST be logged `not_testable` (ADR-0010).

**Patterns and delivery**

- **FR-041**: Confirmation logic MUST live in a separate module that depends on no probe, logging or client-specific code, and that is reusable without the lab (ADR-0008).
- **FR-042**: Client differences MUST be expressed as data or a strategy order informed by the matrix (ADR-0008).
- **FR-043**: The final strategy MUST give per client a first choice, a fallback, and when to refuse the write; every mandatory client MUST have a path or explicit refusal, and each recommendation MUST cite run IDs (ADR-0007, ADR-0008, ADR-0012).
- **FR-044**: Delivered documents MUST include a README (setup and config per client), a manual test script, the compatibility matrix and results; protocol facts MUST be verified against the official spec and SDK documentation first, with any difference reported (and a new ADR if a decision changes) (ADR-0004).
- **FR-045**: The project MUST run automated checks on pushes and pull requests as defined by the CI decision, covering server tests, lints, matrix reproducibility, and redaction checks, without any client automation (ADR-0013, ADR-0005).
- **FR-046**: The work MUST proceed in milestone order M0–M7, with a mandatory stop for owner review after M1 (milestones).

### Key Entities

- **Client**: an AI application under test (name, version, surface, OS, default model, supported transports, queue position).
- **Case**: one elicitation (E01–E08) or model request (C01) scenario with an expected outcome.
- **Pattern**: a fallback (F1–F5) with a flag for whether the model can satisfy it alone.
- **Run record**: one line of evidence; see FR-021. Immutable once saved; overrides are recorded, not rewritten.
- **Verdict**: one of six values, derived from a run and expected outcome, optionally overridden by the owner with a note.
- **Session**: one sitting with the guided command for one client; carries progress and resume position.
- **Compatibility matrix**: generated view of `(client, surface, transport, protocol_version)` rows × cases/patterns, with latest run per sub-case winning and linking to run IDs.
- **Confirmation strategy**: per client, first choice, fallback and refusal condition, with run-ID citations.
- **Confirmation link**: a one-time, expiring token for the F3 page.
- **Sender identity**: the owner's identity on a messaging platform, the only one whose answers are accepted.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The owner completes the control-client session (E01, E04, F1) from one command and records every outcome without typing a run ID or editing a file.
- **SC-002**: After quitting mid-session, restarting resumes at the correct case 100% of the time, with no duplicate or lost records.
- **SC-003**: Recording one case takes the owner no more than two yes/no answers and an optional note, and a full session for one client fits about 10 minutes of manual work.
- **SC-004**: Regenerating the compatibility matrix from the same run files yields an identical document every time, and 100% of non-`untested` cells link to a run ID.
- **SC-005**: Every case E01–E08, C01 and pattern F1–F5 has an automated server test, and the tests run in under 60 seconds with no IDE or chat app.
- **SC-006**: A call without the required capability ends in a clear result within 5 seconds in 100% of cases.
- **SC-007**: By the end of milestone M5, each of the six mandatory clients (Claude Code, Claude Desktop, Claude.ai, LibreChat, Antigravity, OpenClaw) and any other queued clients tested has a verdict, or `untested`/`not_testable` with a reason, for every case (ADR-0009).
- **SC-008**: Zero model-answerable results (C01, F5, F1) are presented anywhere as qualifying for file-write confirmation.
- **SC-009**: Zero tokens or home paths remain in committed records.
- **SC-010**: Every mandatory client has either a documented confirmation path or an explicit refusal, and every recommendation cites at least one run ID.
- **SC-011**: The confirmation module can be imported and exercised on its own without any lab code.
- **SC-012**: After each remote session, the owner confirms the public address no longer answers.

## Assumptions

- The owner is the only tester and the only person who may answer confirmation prompts (ADR-0005, ADR-0010).
- Protocol and SDK facts are as stated in the seed manifest v0.4 until verified in M0; differences are reported rather than silently adopted (ADR-0004).
- The model-completion capability name for C01 is unknown and is mapped from what clients actually send (ADR-0012).
- Test combinations not run are left `untested` (ADR-0003).
- Integration into Dayo Notes Writer is out of scope; this project only produces the evidence and the reusable module (manifest §15).
- Out of scope: old sampling, RAG, MCP Apps UI, tasks, roots, and any automation of client apps (manifest §15, ADR-0005, ADR-0012). OpenClaw is tested once with MCP Apps enabled only as a client setting, not as a feature.
- `docs/adr/README.md` is stale (lists ADR-0012 as Proposed, no 0013 row); the ADR files govern, and the owner will fix the index.
- This is one specification for the whole project; later planning and task generation may split work by milestone (M0–M7), with the M1 stop.

