<!--
Sync Impact Report (temporary; remove before commit)
- Version change: 1.0.0 -> 2.0.0 (MAJOR: Principle III redefined; sampling scope replaced by ADR-0012)
- Modified principles:
  - III. "Sampling Is Out of Scope (ADR-0002)" -> "Model Requests and Instructed Action Are
    Never Confirmation (ADR-0012)"
  - IV. Manual Client Testing Only: now also cites ADR-0011 (guided `lab next`); CI cite 0011 -> 0013
  - V. Evidence: C01/F5 in separate matrix columns (ADR-0012); ADR-0011 verdict derivation
  - VI. Fallbacks: F5 added
  - VII, Workflow: CI citations moved from ADR-0011 to ADR-0013
- Added sections: none. Removed sections: none.
- ADR status at amendment: 0001, 0003-0013 Accepted; 0002 Superseded by 0012 (ignored).
- Follow-up TODOs: docs/adr/README.md index still lists 0012 as Proposed and omits 0013;
  the owner should update it (agent does not edit ADRs).
- Templates reviewed (not modified): plan, spec, tasks templates read the constitution at runtime.
-->
# mcp-elicitation-compat-lab Constitution

## Core Principles

### I. ADRs Are Binding
Accepted ADRs in `docs/adr/` are binding constraints. If a later ADR conflicts with an earlier
one, the later one wins; an ADR marked `Superseded` is ignored (currently ADR-0002). Agents MUST
NOT edit an ADR. A decision changes only through a new ADR that marks the old one
`Superseded by NNNN`. Before any spec, plan or code, the agent MUST read `docs/adr/README.md`,
every numbered ADR in order, then `docs/MANIFEST.md` and `docs/MILESTONES.md`. Every spec and
plan MUST cite the ADR number that justifies each decision. If a requirement would conflict with
an ADR, the agent MUST stop and ask the owner instead of deviating silently.
Rationale: decisions stay traceable and cannot drift quietly.

### II. Elicitation over MRTR Is Primary (ADR-0001, ADR-0003)
The primary subject is elicitation over the 2026-07-28 Multi Round-Trip Requests mechanism
(`input_required`, then the client repeats the call with answers), cases E01-E08. The 2025-11-25
`elicitation/create` path is kept as a compatibility check. One server MUST serve both protocol
versions over both stdio and Streamable HTTP from Phase 1 and answer `server/discover` quickly.
A call without the `elicitation` capability MUST get a plain result and be logged
`not_declared`; it MUST NOT crash or hang. State returned by the client between rounds is
untrusted input and MUST be validated against the spec's integrity requirements. A retried call
MUST NOT repeat a side effect.

### III. Model Requests and Instructed Action Are Never Confirmation (ADR-0012, ADR-0007)
Three terms are used identically in every document: **Elicitation (MRTR)** asks the person;
**Model request (MRTR)**, case C01, asks the client to run one model completion; **Instructed
action**, pattern F5, returns instructions to the model with no protocol request. The deprecated
`sampling/createMessage` request, and anything depending on it, MUST NOT be implemented or tested
(ADR-0002 is superseded). The server MUST send a model request only if the client declares a
model-completion capability; the capability name MUST NOT be assumed, the probe records what the
client actually sends, and otherwise the result is `not_declared`. The model's answer is untrusted:
the server checks structure only. C01 and F5 results MUST NOT qualify for file writes. Only a
person's answer counts as confirmation for file writes, and Dayo Notes Writer MUST NOT use a model
request or instructed action as its only confirmation.
Rationale: a model can satisfy these alone, so they cannot prove a person agreed.

### IV. Manual Client Testing Only (ADR-0005, ADR-0011, ADR-0013)
The owner runs every client test by hand (Claude Code, VS Code with GitHub Copilot, Open WebUI,
Claude Desktop, Claude.ai, LibreChat, Antigravity, OpenClaw). The coding agent builds and tests only the
server, with an in-process SDK client, and MUST NOT launch, drive or automate any IDE or chat app.
Automated tests MUST NOT be presented as evidence of client compatibility. CI MUST NOT automate
real clients. Manual sessions are guided by `uv run lab next --client <name>` (ADR-0011): it
resumes at the next unrecorded case, matches the run to the current client and case (including
stdio runs), and the tester never types run IDs or edits JSON. `x` (nothing reached the server)
and `h` (hang) records have empty server fields and the reason in `notes`. `PROTOCOL.md` MUST
remain a short, exact manual script.

### V. Evidence Decides Verdicts (ADR-0006, ADR-0011, ADR-0012)
Only logged, versioned observations set a verdict. Each run is one JSON line recording client,
version, OS, model, surface, transport, protocol, declared capabilities, outcome and verdict
(`works`, `partial`, `declared_but_broken`, `not_declared`, `not_testable`, `untested`).
`not_testable` MUST carry a reason in `notes`. The CLI derives the verdict against the case's
expected outcome; the tester may override it. `COMPATIBILITY.md` is generated from run files
and MUST NOT be hand-edited; it MUST show C01 and F5 in columns separate from E cases. Elicitation
cases show a random code the person types back; the code is evidence only for elicitation. In
fallbacks the tester records `human_answered`. A pure-confirmation variant without the text field
MUST also be run. Tokens and home paths MUST be redacted before commit, and forms MUST NOT ask for
secrets. Documentation and declared capabilities never set a verdict; untested combinations stay
`untested`.

### VI. Fallbacks Are First-Class (ADR-0007, ADR-0012)
F1 (model asks in chat, then `submit_answer`), F2 (preview token, then `commit`), F3
(confirmation link), F4 (client approval prompt on a destructive-annotated `commit`) and F5
(instructed action) MUST be specified, built and tested alongside elicitation. A pattern the
model can satisfy alone MUST NOT count as confirmation for file writes. F1 and F5 never qualify
for writes; F2 qualifies only where the client forces approval of `commit`; F3 is safe only if
the model has no browser or HTTP tool and needs a served page even over stdio; F4 depends on
client settings, which MUST be recorded.

### VII. Reusable Patterns Module Is Isolated (ADR-0008, ADR-0013)
Confirmation logic lives in its own module that probe tools call. That module MUST NOT depend on
probe, logging or client-specific code, so Dayo Notes Writer can reuse it. Client differences are
expressed as data or a strategy order informed by the matrix. An AST/import test in CI MUST
enforce this boundary.

### VIII. Small, Deterministic, Safe (ADR-0004, ADR-0010)
Python, `uv`, the official `mcp` SDK 2.x and Pydantic, running on Linux/WSL. No LLM API calls,
third-party services, database, plugin system or dashboard. The agent MUST read current SDK and
spec docs rather than write the API from memory. Results are files in the repo. Any remote
exposure MUST require authentication, expose probe tools only, and be closed after each session;
the server MUST have no access to the vault or other personal files. A client that cannot
authenticate is logged `not_testable`, never tested on an open endpoint.

## Technical and Safety Constraints

- Out of scope: `sampling/createMessage`, Dayo Notes Writer integration, RAG, MCP Apps UI, tasks,
  roots, and any automation of client apps (ADR-0005, ADR-0012).
- Client queue after the MCP Inspector control (ADR-0009): Claude Code, VS Code, Open WebUI,
  Claude Desktop, Claude.ai, LibreChat, Antigravity, OpenClaw. The order is an estimate, not a result.
  Claude Code, Claude Desktop, Claude.ai, LibreChat, Antigravity and OpenClaw are mandatory; Ollama is dropped.
- Protocol facts in `docs/MANIFEST.md` MUST be verified against the official spec and SDK docs;
  differences are reported, with a new ADR if a decision changes.
- Python and `uv.lock` updates are manual so SDK changes do not disrupt mid-test runs (ADR-0013).
- The final deliverable is a documented, reusable strategy per client: first choice, fallback,
  and when to refuse the write. Each recommendation MUST point to run IDs.

## Development Workflow and Quality Gates

- Work follows the milestones in `docs/MILESTONES.md` (M0-M7); a milestone starts only when the
  previous one meets its exit criteria, and M1 ends with a stop for owner review.
- CI is one read-only GitHub Actions workflow on `ubuntu-latest`, Python 3.12 (ADR-0013):
  `ruff check`, `ruff format --check`, `mypy`, `pytest`, run-file schema validation,
  `COMPATIBILITY.md` drift check, and a redaction scan. Permissions are `contents: read`,
  third-party actions are pinned by full commit SHA, and Dependabot covers `github-actions` only.
  CI never pushes commits; `COMPATIBILITY.md` is regenerated and committed locally.
- Every case (E01-E08, C01) and pattern (F1-F5) MUST have a server test before its milestone
  closes. Passing CI verifies server, schema, boundary and redaction rules only.
- Specs and plans MUST include an ADR reference per decision and a Constitution Check against
  principles I-VIII.

## Governance

This constitution supersedes other practices except Accepted ADRs, which it incorporates; on any
conflict the agent stops and asks the owner (Principle I). Amendments require owner approval, a
documented rationale, and a version bump. Versioning is semantic: MAJOR for removed or
redefined principles, MINOR for added or materially expanded principles or sections, PATCH for
clarifications. Changes to a decision recorded in an ADR require a new ADR first. Every spec,
plan and review MUST verify compliance with this constitution, and any complexity beyond the
minimal scope of ADR-0004 MUST be justified in writing.

**Version**: 2.0.1 | **Ratified**: 2026-12-29 | **Last Amended**: 2026-12-30
